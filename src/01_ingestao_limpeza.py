"""Passo 1 - Ingestao e limpeza dos dados abertos da CCEE (monitoramento prudencial).

Le os arquivos brutos de `data/raw` (ou do diretorio em $CCEE_RAW_DIR),
aplica as regras descritas em ANALISE_TABELAS_ANALYTICS.md e grava tabelas
limpas em Parquet em `data/staging/`, com um relatorio `_relatorio_ingestao.json`.

Regras principais (todas verificadas contra os dados, ver relatorio de analise):
- encoding decidido POR LINHA (utf-8 -> cp1252 -> latin-1) e correcao de mojibake;
- separador por arquivo (';' na maioria, ',' em desligamento);
- decimal em PONTO nos CSVs da CCEE; virgula gera erro em vez de conversao silenciosa;
- ultima linha truncada (download interrompido) e descartada com aviso;
- CNPJ normalizado para 14 digitos; arquivos duplicados "(1)", "(2)" sao ignorados;
- Fator de Alavancagem: grao CNPJ x CODIGO_EVENTO; Regularizacao (7o digito = 1)
  preenche o evento Ordinario correspondente; PLA negativo vem da observacao.

Uso:  python src/01_ingestao_limpeza.py
"""
from __future__ import annotations

import io
import json
import os
import re
import unicodedata
from contextlib import contextmanager
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = Path(os.environ.get("CCEE_RAW_DIR", ROOT / "data" / "raw"))
OUT = Path(os.environ.get("CCEE_STAGING_DIR", ROOT / "data" / "staging"))

RELATORIO: dict[str, dict] = {}


def avisar(tabela: str, msg: str) -> None:
    RELATORIO.setdefault(tabela, {}).setdefault("avisos", []).append(msg)
    print(f"  [aviso] {tabela}: {msg}")


# --------------------------------------------------------------------------- leitura

def corrigir_mojibake(s: str) -> str:
    """Desfaz UTF-8 lido como cp1252 ('Ã§Ã£' -> 'çã'), inclusive em dupla camada."""
    for _ in range(2):
        if "Ã" not in s and "Â" not in s:
            break
        try:
            s = s.encode("cp1252").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            break
    return s


def decodificar_linha(b: bytes) -> str:
    try:
        s = b.decode("utf-8")
    except UnicodeDecodeError:
        try:
            s = b.decode("cp1252")
        except UnicodeDecodeError:
            s = b.decode("latin-1")
    return corrigir_mojibake(s)


def ler_texto(path: Path) -> str:
    dados = path.read_bytes()
    if dados.startswith(b"\xef\xbb\xbf"):
        dados = dados[3:]
    linhas = dados.replace(b"\r\n", b"\n").split(b"\n")
    return "\n".join(decodificar_linha(l) for l in linhas)


def remover_linha_truncada(texto: str, sep: str, tabela: str = "", arquivo: str = "") -> str:
    """Se o arquivo nao termina em quebra de linha e a ultima linha tem menos campos
    que o cabecalho, ela veio de um download interrompido: descarta."""
    if texto.endswith("\n"):
        return texto
    cabecalho = texto.split("\n", 1)[0]
    corpo, _, ultima = texto.rpartition("\n")
    if ultima.count(sep) < cabecalho.count(sep):
        avisar(tabela, f"{arquivo}: ultima linha truncada descartada -> {ultima[:80]!r}")
        return corpo + "\n"
    return texto


def ler_csv(arquivos: list[str], sep: str, tabela: str) -> pd.DataFrame:
    partes = []
    for nome in arquivos:
        path = RAW / nome
        if not path.exists():
            avisar(tabela, f"arquivo ausente: {nome}")
            continue
        texto = remover_linha_truncada(ler_texto(path), sep, tabela, nome)
        df = pd.read_csv(io.StringIO(texto), sep=sep, dtype=str, keep_default_na=False)
        df = df.apply(lambda c: c.str.strip()).replace("", None)
        df.columns = [c.strip().strip('"') for c in df.columns]
        df["arquivo_origem"] = nome
        partes.append(df)
    df = pd.concat(partes, ignore_index=True)
    RELATORIO.setdefault(tabela, {})["arquivos"] = arquivos
    RELATORIO[tabela]["linhas_lidas"] = len(df)
    return df


@contextmanager
def excel_tolerante():
    """Planilhas do Boletim trazem o texto 'NULL' em celulas tipadas como numero, o que
    derruba o openpyxl. Durante a leitura, valores nao numericos viram vazio."""
    import openpyxl.worksheet._reader as rd

    original = rd._cast_number

    def seguro(v):
        try:
            return original(v)
        except ValueError:
            return None

    rd._cast_number = seguro
    try:
        yield
    finally:
        rd._cast_number = original


# --------------------------------------------------------------------- normalizacao

def norm_cnpj(s: pd.Series) -> pd.Series:
    d = s.astype("string").str.replace(r"\D", "", regex=True)
    d = d.where(d.str.len().between(1, 14))
    return d.str.zfill(14)


def norm_rotulo(s: pd.Series) -> pd.Series:
    """'Consumidor Especial' -> 'CONSUMIDOR_ESPECIAL'; 'Regularização' -> 'REGULARIZACAO'."""
    def f(v):
        if v is None or pd.isna(v):
            return None
        v = unicodedata.normalize("NFKD", str(v)).encode("ascii", "ignore").decode()
        return re.sub(r"[^A-Z0-9]+", "_", v.upper()).strip("_") or None
    return s.map(f).astype("string")


def to_num(s: pd.Series, nome: str = "") -> pd.Series:
    """Decimal em ponto (padrao dos CSVs da CCEE). Virgula indica arquivo fora do padrao:
    falha explicita em vez de remover o separador e corromper o valor."""
    s = s.astype("string")
    if s.str.contains(",", regex=False).any():
        raise ValueError(f"coluna {nome!r} tem virgula decimal; trate o arquivo separadamente")
    n = pd.to_numeric(s, errors="coerce")
    invalidos = int((n.isna() & s.notna()).sum())
    if invalidos:
        raise ValueError(f"coluna {nome!r}: {invalidos} valores nao numericos")
    return n


def to_ano_mes(s: pd.Series) -> pd.Series:
    n = pd.to_numeric(s, errors="coerce").astype("Int64")
    ok = n.isna() | ((n // 100).between(2000, 2100) & (n % 100).between(1, 12))
    if not ok.all():
        raise ValueError(f"ano_mes invalido: {s[~ok].head().tolist()}")
    return n


def to_data(s: pd.Series) -> pd.Series:
    """Aceita 'dd/mm/aaaa', 'd/m/aaaa' e 'dd/mm/aaaa hh:mm:ss'; '-' vira nulo."""
    if pd.api.types.is_datetime64_any_dtype(s):
        return s.dt.normalize()
    s = s.astype("string").str.strip().replace({"-": None, "": None})
    s = s.str.split(" ").str[0]
    d = pd.to_datetime(s, format="%d/%m/%Y", errors="coerce")
    invalidos = int((d.isna() & s.notna()).sum())
    if invalidos:
        raise ValueError(f"{invalidos} datas invalidas, ex.: {s[d.isna() & s.notna()].head(3).tolist()}")
    return d


# Sequencias tipicas de UTF-8 lido como cp1252 ('Ã§', 'Ã£', 'Ã©'...); 'ÇÃ' legitimo nao casa.
MOJIBAKE_RESIDUAL = r"Ã[-¿Œ-™]"


SUBMERCADO = {"SUDESTE": "SE/CO", "SUDESTE/CENTRO-OESTE": "SE/CO", "SUL": "S",
              "NORDESTE": "NE", "NORTE": "N"}


def norm_submercado(s: pd.Series) -> pd.Series:
    u = s.astype("string").str.upper().str.strip()
    out = u.map(SUBMERCADO)
    desconhecidos = set(u[u.notna() & out.isna()])
    if desconhecidos:
        raise ValueError(f"submercado desconhecido: {desconhecidos}")
    return out.astype("string")


def sim_nao(s: pd.Series) -> pd.Series:
    r = norm_rotulo(s)
    return r.map({"SIM": True, "NAO": False}).astype("boolean")


# ------------------------------------------------------------------------- gravacao

def gravar(df: pd.DataFrame, nome: str, chave: list[str] | None = None) -> None:
    if chave:
        dup = int(df.duplicated(chave).sum())
        if dup:
            raise AssertionError(f"{nome}: {dup} duplicatas na chave {chave}")
    OUT.mkdir(parents=True, exist_ok=True)
    destino = OUT / f"{nome}.parquet"
    con = duckdb.connect()
    con.register("df", df)
    con.execute(f"COPY df TO '{destino.as_posix()}' (FORMAT parquet)")
    con.close()
    r = RELATORIO.setdefault(nome, {})
    r["linhas_saida"] = len(df)
    r["chave"] = chave
    print(f"  -> {destino.name}: {len(df):,} linhas")


# ------------------------------------------------------------------------- tabelas

ANO_MES_DESOBRIGACAO_9MW = 202605


def consolidar_fator_alavancagem(ev: pd.DataFrame) -> pd.DataFrame:
    """Um registro por CNPJ x evento-base. A Regularizacao (codigo com 7o digito = 1)
    preenche o Ordinario nao informado no prazo; o valor dela prevalece quando existe."""
    cols = ["cnpj", "codigo_evento_base", "fator_alavancagem", "fa_informado",
            "observacao", "data_envio", "data_inicio_evento"]
    ordn = ev[ev["categoria_evento"] == "ORDINARIO"]
    reg = ev[ev["categoria_evento"] == "REGULARIZACAO"][cols]
    m = ordn.merge(reg, on=["cnpj", "codigo_evento_base"], how="outer",
                   suffixes=("", "_reg"), indicator=True)

    so_reg = m["_merge"] == "right_only"
    if so_reg.any():
        avisar("fato_fator_alavancagem", f"{int(so_reg.sum())} regularizacoes sem evento ordinario")
        base = ev[ev["categoria_evento"] == "REGULARIZACAO"].set_index(["cnpj", "codigo_evento_base"])
        for c in ["sigla_agente", "razao_social", "classe_agente", "ano_mes", "tipo_evento", "num_evento"]:
            m.loc[so_reg, c] = base.loc[list(zip(m.loc[so_reg, "cnpj"], m.loc[so_reg, "codigo_evento_base"])), c].values

    m["flag_regularizado"] = m["_merge"] != "left_only"
    m["informado_no_prazo"] = m["fa_informado"].where(m["_merge"] != "right_only")
    m["fator_alavancagem"] = m["fator_alavancagem_reg"].combine_first(m["fator_alavancagem"])
    m["observacao"] = m["observacao_reg"].combine_first(m["observacao"])
    m["data_envio"] = m["data_envio_reg"].combine_first(m["data_envio"])
    m["data_inicio_evento"] = m["data_inicio_evento"].combine_first(m["data_inicio_evento_reg"])

    obs = norm_rotulo(m["observacao"]).fillna("")
    m["flag_pla_negativo"] = obs.str.contains("PATRIMONIO_LIQUIDO_AJUSTADO_NEGATIVO")
    m["flag_novo_gerador"] = obs.str.contains("NOVO_GERADOR")

    # Situacao do FA no evento. Regra de PL zero, da pagina publica da CCEE
    # (ccee.org.br/fator-de-alavancagem, verificada em 06/12/2026): "Os agentes que nao possuem
    # valores calculados de FA e sem texto de observacao possuem PL igual a zero."
    # Coerente com a NT Conjunta 15/2025-SGM-SFF/ANEEL, par. 101 (PL zero inviabiliza o calculo,
    # pois e o denominador). Vale para quem enviou a declaracao (no prazo ou por regularizacao):
    # quem nunca enviou e NAO_INFORMADO. Risco calculado igual a zero aparece como FA = 0 e
    # continua CALCULADO; FA nulo nunca deve ser imputado como zero.
    sem_valor = m["fator_alavancagem"].isna()
    enviou = (m["informado_no_prazo"] == True) | m["flag_regularizado"]
    situacao = pd.Series("CALCULADO", index=m.index, dtype="string")
    situacao[sem_valor & ~enviou] = "NAO_INFORMADO"
    situacao[sem_valor & enviou & (obs == "")] = "NAO_CALCULAVEL_PL_ZERO"
    situacao[sem_valor & m["flag_novo_gerador"]] = "NOVO_GERADOR_AMORTIZANDO"
    situacao[sem_valor & m["flag_pla_negativo"]] = "PLA_NEGATIVO"
    restantes = sem_valor & (situacao == "CALCULADO")
    if restantes.any():  # nulo com observacao desconhecida
        situacao[restantes] = "NULO_OBSERVACAO_NAO_MAPEADA"
        avisar("fato_fator_alavancagem",
               f"{int(restantes.sum())} FA nulos com observacao nao mapeada: {sorted(set(obs[restantes]))[:5]}")
    m["situacao_fa"] = situacao
    m["flag_pl_zero"] = situacao == "NAO_CALCULAVEL_PL_ZERO"
    # Despacho no 1.804/2026 (Comunicado CCEE CO 392/26): a partir do evento mensal de mai/2026,
    # consumidores com consumo <= 9 MW medios em todos os 12 meses da janela movel ficam
    # dispensados. O evento mensal cai de ~13 mil para ~380 CNPJs; series e benchmarks do
    # evento mensal nao sao comparaveis antes e depois desse marco.
    m["periodo_desobrigacao_9mw"] = m["ano_mes"] >= ANO_MES_DESOBRIGACAO_9MW

    return m[["cnpj", "sigla_agente", "razao_social", "classe_agente", "ano_mes",
              "codigo_evento_base", "tipo_evento", "num_evento", "data_inicio_evento",
              "fator_alavancagem", "situacao_fa", "informado_no_prazo", "flag_regularizado",
              "flag_pla_negativo", "flag_pl_zero", "flag_novo_gerador", "periodo_desobrigacao_9mw",
              "observacao", "data_envio"]
             ].sort_values(["ano_mes", "codigo_evento_base", "cnpj"], ignore_index=True)


def fator_alavancagem() -> None:
    t = "stg_fator_alavancagem_eventos"
    df = ler_csv([f"fator_alavancagem_{a}.csv" for a in range(2023, 2027)], ";", t)
    for c, v in {"TIPO_CALCULO": "Var + Stress"}.items():
        outros = set(df[c].dropna()) - {v}
        if outros:
            avisar(t, f"{c} com valores novos: {outros}")
    cod = df["CODIGO_EVENTO"]
    # Dicionario CCEE: AAAAMMEPP, E = 0 Ordinario / 1 Regularizacao, PP = 00 mensal / 01-04 semana.
    # Os dados tambem trazem PP = 05 (meses com 5 eventos semanais), nao previsto no dicionario.
    if not cod.str.fullmatch(r"\d{6}[01]\d{2}").all():
        raise ValueError("CODIGO_EVENTO fora do padrao AAAAMMEPP")
    pp = cod.str[7:].astype(int)
    if (pp > 5).any():
        avisar(t, f"semanas PP > 05 no CODIGO_EVENTO: {sorted(set(pp[pp > 5]))}")
    mensal_inconsistente = (pp == 0) != (df["TIPO_EVENTO"] == "Evento Mensal")
    if mensal_inconsistente.any():
        avisar(t, f"{int(mensal_inconsistente.sum())} linhas com PP divergente de TIPO_EVENTO")
    ev = pd.DataFrame({
        "cnpj": norm_cnpj(df["CNPJ"]),
        "sigla_agente": df["SIGLA_AGENTE"],
        "razao_social": df["NOME_RAZAO_SOCIAL"],
        "classe_agente": norm_rotulo(df["NOME_CLASSE"]),
        "ano_mes": to_ano_mes(df["MES_DO_EVENTO"]),
        "codigo_evento": cod,
        "codigo_evento_base": cod.str[:6] + "0" + cod.str[7:],
        "num_evento": cod.str[7:].astype(int),
        "tipo_evento": norm_rotulo(df["TIPO_EVENTO"]).str.replace("EVENTO_", "", regex=False),
        "categoria_evento": norm_rotulo(df["CATEGORIA_EVENTO"]),
        "data_inicio_evento": to_data(df["DATA_INICIO_EVENTO"]),
        "fator_alavancagem": to_num(df["FATOR_ALAVANCAGEM"], "FATOR_ALAVANCAGEM"),
        "fa_informado": sim_nao(df["FATOR_ALAVANCAGEM_INFORMADO"]),
        "observacao": df["OBSERVACAO_FATOR_ALAVANCAGEM"],
        "data_envio": to_data(df["DATA_ENVIO_FATOR_ALAVANCAGEM"]),
        "versao_calculo": df["VERSAO_CALCULO"],
        "arquivo_origem": df["arquivo_origem"],
    })
    inconsistentes = (ev["categoria_evento"] == "REGULARIZACAO") != (cod.str[6] == "1")
    if inconsistentes.any():
        avisar(t, f"{int(inconsistentes.sum())} linhas com categoria divergente do 7o digito do codigo")
    if (ev["fator_alavancagem"] < 0).any():
        avisar(t, "ha fatores de alavancagem negativos")

    antes = len(ev)
    ev = (ev.sort_values("data_envio", na_position="first")
            .drop_duplicates(["cnpj", "codigo_evento"], keep="last")
            .sort_values(["ano_mes", "codigo_evento", "cnpj"], ignore_index=True))
    RELATORIO[t]["duplicatas_removidas"] = antes - len(ev)
    gravar(ev, t, ["cnpj", "codigo_evento"])
    gravar(consolidar_fator_alavancagem(ev), "fato_fator_alavancagem", ["cnpj", "codigo_evento_base"])


def montante_mcp() -> None:
    t = "fato_mcp"
    df = ler_csv([f"montante_mensal_mcp_agente_{a}.csv" for a in range(2023, 2027)], ";", t)
    v = to_num(df["VALOR_LIQUIDAR"], "VALOR_LIQUIDAR")
    out = pd.DataFrame({
        "ano_mes": to_ano_mes(df["MES_REFERENCIA"]),
        "cod_agente": pd.to_numeric(df["CODIGO_AGENTE"]).astype("Int64"),
        "sigla_agente": df["SIGLA_AGENTE"],
        "valor_liquidar": v,
        "posicao": pd.Series(["CREDOR" if x > 0 else "DEVEDOR" if x < 0 else "ZERO" for x in v], dtype="string"),
        "arquivo_origem": df["arquivo_origem"],
    })
    gravar(out, t, ["ano_mes", "cod_agente"])


def consumo() -> None:
    t = "fato_consumo"
    df = ler_csv([f"consumo_mensal_perfil_agente_{a}.csv" for a in range(2024, 2027)], ";", t)
    out = pd.DataFrame({
        "ano_mes": to_ano_mes(df["MES_REFERENCIA"]),
        "cod_agente": pd.to_numeric(df["COD_AGENTE"]).astype("Int64"),
        "razao_social": df["NOME_EMPRESARIAL"],
        "cod_perf_agente": pd.to_numeric(df["COD_PERF_AGENTE"]).astype("Int64"),
        "sigla_perfil_agente": df["SIGLA_PERFIL_AGENTE"],
        "cnpj": norm_cnpj(df["CNPJ"]),
        # Dicionario CCEE: TRC = consumo total do perfil por submercado e periodo [MWh];
        # TGGC = consumo da geracao do perfil por submercado e periodo [MWh].
        # Sao grandezas distintas: nao somar uma com a outra.
        "consumo_total_mwh": to_num(df["VALOR_TRC"], "VALOR_TRC"),
        "consumo_geracao_mwh": to_num(df["VALOR_TGGC"], "VALOR_TGGC"),
        "arquivo_origem": df["arquivo_origem"],
    })
    for c in ["consumo_total_mwh", "consumo_geracao_mwh"]:
        neg = int((out[c] < 0).sum())
        if neg:
            avisar(t, f"{c}: {neg} valores negativos")
    RELATORIO[t]["perfis_com_trc_e_tggc"] = int(
        (out["consumo_total_mwh"].notna() & out["consumo_geracao_mwh"].notna()).sum())
    meses = sorted(out["ano_mes"].dropna().unique())
    # a serie deve comecar em janeiro do primeiro ano (o corte de download remove os meses iniciais)
    esperado = pd.period_range(str(meses[0])[:4] + "01", str(meses[-1]), freq="M").strftime("%Y%m").astype(int)
    faltando = sorted(set(esperado) - set(meses))
    if faltando:
        avisar(t, f"meses ausentes na serie: {faltando}")
    gravar(out, t, ["ano_mes", "cod_perf_agente"])


def nao_aporte() -> None:
    t = "fato_nao_aporte"
    df = ler_csv([f"nao_aporte_garantia_financeira_{a}.csv" for a in range(2024, 2027)], ";", t)
    calc = to_num(df["GARANTIA_CALCULADA"], "GARANTIA_CALCULADA")
    nap = to_num(df["GARANTIA_NAO_APORTADA"], "GARANTIA_NAO_APORTADA")
    out = pd.DataFrame({
        "ano_mes": to_ano_mes(df["MES_REFERENCIA"]),
        "cnpj": norm_cnpj(df["CNPJ_AGENTE"]),
        "sigla_agente": df["SIGLA_AGENTE"],
        "razao_social": df["RAZAO_SOCIAL"],
        "representante": df["REPRESENTANTE"],
        "classe_agente": norm_rotulo(df["CLASSE"]),
        "garantia_calculada": calc,
        "garantia_nao_aportada": nap,
        "montante_contrato_ajustado": to_num(df["MONTANTE_CONTRATO_AJUSTADO"], "MONTANTE_CONTRATO_AJUSTADO"),
        "razao_nao_aporte": (nap / calc).where(calc > 0),
        "arquivo_origem": df["arquivo_origem"],
    })
    excede = int((nap > calc + 0.01).sum())
    if excede:
        avisar(t, f"{excede} linhas com garantia nao aportada > calculada")
    gravar(out, t, ["ano_mes", "cnpj"])


def lista_perfil() -> None:
    t = "dim_perfil"
    df = ler_csv(["lista_perfil_2025.csv"], ";", t)
    out = pd.DataFrame({
        "cod_perf_agente": pd.to_numeric(df["COD_PERF_AGENTE"]).astype("Int64"),
        "cod_agente": pd.to_numeric(df["COD_AGENTE"]).astype("Int64"),
        "sigla_agente": df["SIGLA_AGENTE"],
        "razao_social": df["NOME_EMPRESARIAL"],
        "cnpj": norm_cnpj(df["CNPJ"]),
        "sigla_perfil_agente": df["SIGLA_PERFIL_AGENTE"],
        "classe_perfil": norm_rotulo(df["CLASSE_PERFIL_AGENTE"]),
        "status_perfil": norm_rotulo(df["STATUS_PERFIL"]),
        "categoria_agente": norm_rotulo(df["CATEGORIA_AGENTE"]),
        "submercado": norm_submercado(df["SUBMERCADO"]),
        "varejista": sim_nao(df["VAREJISTA"]),
    })
    gravar(out, t, ["cod_perf_agente"])

def ponte_agente() -> None:
    """cod_agente -> cnpj. O MCP nao traz CNPJ: a ponte usa a lista de perfis e,
    para agentes que nao estao nela, os pares cod_agente/CNPJ do arquivo de consumo."""
    t = "dim_agente_ponte"
    perfil = pd.read_parquet(OUT / "dim_perfil.parquet",
                             columns=["cod_agente", "cnpj", "sigla_agente", "razao_social"])
    perfil = perfil.drop_duplicates("cod_agente").assign(fonte_ponte="lista_perfil")
    cons = (pd.read_parquet(OUT / "fato_consumo.parquet",
                            columns=["ano_mes", "cod_agente", "cnpj", "razao_social"])
              .sort_values("ano_mes").drop_duplicates("cod_agente", keep="last")
              .drop(columns="ano_mes").assign(sigla_agente=None, fonte_ponte="consumo"))
    cons = cons[~cons["cod_agente"].isin(perfil["cod_agente"])]
    ponte = pd.concat([perfil, cons], ignore_index=True).sort_values("cod_agente", ignore_index=True)
    if ponte["cnpj"].duplicated().any():
        avisar(t, f"{int(ponte['cnpj'].duplicated().sum())} CNPJs associados a mais de um cod_agente")
    mcp = pd.read_parquet(OUT / "fato_mcp.parquet", columns=["cod_agente"]).drop_duplicates()
    orfaos = int((~mcp["cod_agente"].isin(ponte["cod_agente"])).sum())
    avisar(t, f"{orfaos} de {len(mcp)} cod_agente do MCP sem CNPJ na ponte")
    gravar(ponte, t, ["cod_agente"])


def lista_agente_associado() -> None:
    t = "dim_agente_associado_mensal"
    df = ler_csv(["lista_agente_associado_2025.csv", "lista_agente_associado_2026.csv"], ";", t)
    out = pd.DataFrame({
        "ano_mes": to_ano_mes(df["MES_REFERENCIA"]),
        "cnpj": norm_cnpj(df["CNPJ"]),
        "sigla_agente": df["SIGLA_AGENTE"],
        "razao_social": df["RAZAO_SOCIAL"],
        "classe_agente": norm_rotulo(df["CLASSE_AGENTE"]),
        "categoria_agente": norm_rotulo(df["CATEGORIA_AGENTE"]),
        "situacao_comercializador": df["SITUACAO_COMERCIALIZADOR"],
        "situacao_varejista": df["SITUACAO_VAREJISTA"],
        "uf": df["ESTADO"],
        "varejista": sim_nao(df["INDICADOR_VAREJISTA"]),
    })
    residuo = int(out["razao_social"].fillna("").str.contains(MOJIBAKE_RESIDUAL).sum())
    if residuo:
        avisar(t, f"{residuo} razoes sociais ainda com mojibake apos correcao")
    gravar(out, t, ["ano_mes", "cnpj"])


def pld() -> None:
    t = "dim_pld_diario"
    arquivos = sorted(p.name for p in RAW.glob("pld_media_diaria_20??.csv"))
    df = ler_csv(arquivos, ";", t)
    out = pd.DataFrame({
        "data": to_data(df["DIA"]),
        "ano_mes": to_ano_mes(df["MES_REFERENCIA"]),
        "submercado": norm_submercado(df["SUBMERCADO"]),
        "pld": to_num(df["PLD_MEDIA_DIA"], "PLD_MEDIA_DIA"),
    })
    if (out["pld"] <= 0).any() or out["pld"].isna().any():
        raise ValueError("PLD nulo ou <= 0")
    if (out["data"].dt.strftime("%Y%m").astype(int) != out["ano_mes"]).any():
        raise ValueError("DIA fora do MES_REFERENCIA informado")

    # Linhas repetidas com o mesmo valor (ocorre no arquivo de 2023) sao descartadas;
    # o mesmo dia/submercado com valores diferentes interrompe a carga.
    antes = len(out)
    out = out.drop_duplicates()
    conflito = out.duplicated(["data", "submercado"], keep=False)
    if conflito.any():
        raise ValueError(f"PLD com valores conflitantes: {out[conflito].head(4).to_dict('records')}")
    RELATORIO[t]["linhas_repetidas_removidas"] = antes - len(out)
    if antes != len(out):
        avisar(t, f"{antes - len(out)} linhas repetidas (mesmo dia, submercado e valor) removidas")

    out = out.sort_values(["data", "submercado"], ignore_index=True)
    gravar(out, t, ["data", "submercado"])

    # Dias ausentes por ano, entre 1o de janeiro e o ultimo dia publicado.
    dias = out.groupby("data")["submercado"].nunique()
    incompletos = dias[dias < 4]
    if len(incompletos):
        avisar(t, f"{len(incompletos)} dias sem os 4 submercados: {incompletos.index[:5].date.tolist()}")
    for ano, grupo in out.groupby(out["data"].dt.year):
        esperado = pd.date_range(f"{ano}-01-01", grupo["data"].max(), freq="D")
        faltam = esperado.difference(grupo["data"].unique())
        if len(faltam):
            avisar(t, f"{ano}: {len(faltam)} dias ausentes ate {grupo['data'].max().date()}, ex.: "
                      f"{[d.strftime('%d/%m') for d in faltam[:8]]}")
    anos = sorted(int(a) for a in out["data"].dt.year.unique())
    avisar(t, f"anos de PLD disponiveis: {anos}")
    # Mesmo contrato de dim_pld_referencia (sql/01_ddl_monitoramento_ccee.sql):
    # ano_mes 'YYYY-MM', valores com 2 casas decimais.
    mensal = (out.groupby(["ano_mes", "submercado"])["pld"]
                 .agg(pld_medio_rs="mean", pld_min_rs="min", pld_max_rs="max",
                      desvio_padrao_rs="std", dias_com_dado="count")
                 .reset_index())
    mensal["ano_mes"] = mensal["ano_mes"].astype(str).str[:4] + "-" + mensal["ano_mes"].astype(str).str[4:]
    cols = ["pld_medio_rs", "pld_min_rs", "pld_max_rs", "desvio_padrao_rs"]
    mensal[cols] = mensal[cols].round(2)
    gravar(mensal, "dim_pld_referencia", ["ano_mes", "submercado"])


def url_fa() -> None:
    t = "dim_url_fator_alavancagem"
    df = ler_csv(["url_fator_alavancagem_2025.csv"], ";", t)
    out = pd.DataFrame({
        "cnpj": norm_cnpj(df["CNPJ"]),
        "sigla_agente": df["SIGLA_AGENTE"],
        "data_atualizacao": to_data(df["DATA_ATUALIZACAO"]),
        "url": df["URL_FATOR_ALAVANCAGEM"],
    })
    # mesma URL do mesmo agente com datas diferentes: vale a atualizacao mais recente
    out = (out.sort_values("data_atualizacao")
              .drop_duplicates(["cnpj", "url"], keep="last", ignore_index=True))
    gravar(out, t, ["cnpj", "url"])


def desligamento() -> None:
    t = "fato_desligamento"
    df = ler_csv(["desligamento_compulsorio_2026.csv", "desligamento_voluntario_2026.csv"], ",", t)
    csv = pd.DataFrame({
        "cnpj": norm_cnpj(df["CNPJ_DESLIGADO"]),
        "agente": df["AGENTE_DESLIGADO"],
        "classe_agente": norm_rotulo(df["CLASSE_DESLIGADO"]),
        "data_desligamento": to_data(df["DATA_DESLIGAMENTO"]),
        "tipo_desligamento": norm_rotulo(df["TIPO_DESLIGAMENTO"]),
        "tipo_sucessao": norm_rotulo(df["TIPO_SUCESSAO"]),
        "cnpj_sucessor": norm_cnpj(df["CNPJ_SUCESSOR"]),
        "agente_sucessor": df["AGENTE_SUCESSOR"],
        "classe_sucessor": norm_rotulo(df["CLASSE_SUCESSOR"]),
        "reuniao_cad": pd.to_numeric(df["REUNIAO_CAD"]).astype("Int64"),
        "fonte": "csv_2026",
    })

    # O Boletim tem desligamentos que nao estao nos CSVs (e vice-versa): unir as fontes.
    boletim = RAW / "DadosBoletimSeguranca.xlsx"
    partes = [csv]
    if boletim.exists():
        with excel_tolerante():
            for aba, tipo in [("Desligamento Compulsório", "COMPULSORIO"),
                              ("Desligamento Voluntário", "VOLUNTARIO")]:
                x = pd.read_excel(boletim, sheet_name=aba, dtype=str)
                x = x.apply(lambda c: c.str.strip()).replace({"": None, "-": None})
                partes.append(pd.DataFrame({
                    "cnpj": norm_cnpj(x["CNPJ Desligado"]),
                    "agente": x["Agente Desligado"],
                    "classe_agente": norm_rotulo(x["Classe Desligado"]),
                    "data_desligamento": to_data(x["Data do Desligamento"]),
                    "tipo_desligamento": tipo,
                    "tipo_sucessao": norm_rotulo(x["Tipo de Sucessão"]),
                    "cnpj_sucessor": norm_cnpj(x["CNPJ Sucessor"]),
                    "agente_sucessor": x["Agente Sucessor"],
                    "classe_sucessor": norm_rotulo(x["Classe Sucessor"]),
                    "reuniao_cad": pd.to_numeric(x["Reunião do CAd"]).astype("Int64"),
                    "fonte": "boletim_seguranca",
                }))
    else:
        avisar(t, "Boletim de Seguranca nao encontrado; usando so os CSVs")

    # Terceiro tipo: desligados por descumprimento (quase disjunto de compulsorio/voluntario).
    desc = pd.read_parquet(OUT / "fato_descumprimento.parquet")
    desc = desc[desc["status"] == "DESLIGADO"].sort_values("reuniao_cad")
    desc = desc.groupby(["cnpj", "data_desligamento"], as_index=False).agg(
        agente=("sigla_agente", "first"), classe_agente=("classe_agente", "first"),
        reuniao_cad=("reuniao_cad", "max"))
    partes.append(desc.assign(tipo_desligamento="DESCUMPRIMENTO", fonte="descump"))

    out = pd.concat(partes, ignore_index=True)
    out["tipo_desligamento"] = out["tipo_desligamento"].astype("string")
    out = out.drop_duplicates(["cnpj", "data_desligamento", "tipo_desligamento"], keep="first")
    RELATORIO[t]["por_fonte"] = out["fonte"].value_counts().to_dict()
    gravar(out.sort_values(["data_desligamento", "cnpj"], ignore_index=True), t,
           ["cnpj", "data_desligamento", "tipo_desligamento"])


# Dicionario CCEE (desligamento por descumprimento): STATUS possiveis.
STATUS_DESCUMPRIMENTO = {"DESLIGADO", "EM_ANDAMENTO", "SUSPENSO_ART_54_REN_957_2021",
                         "SUSPENSO_D_A_R", "SUSPENSO_DJ", "ARQUIVADO"}


def descumprimento() -> None:
    """Procedimentos de desligamento por descumprimento, uma linha por tipo de descumprimento.

    A coluna InicioMonitDeslig do export muda de sentido conforme o status (verificado nos dados):
    - DESLIGADO: e a DATA_DESLIGAMENTO do dicionario (inicio dos efeitos do desligamento);
    - SUSPENSO_ART_54: e o INICIO_MONITORAMENTO; FimMonit e o FIM_MONITORAMENTO (~6 meses).
    Por isso ela e separada em duas colunas.
    """
    t = "fato_descumprimento"
    path = RAW / "descump_04-12-2026.xlsx"
    with excel_tolerante():
        x = pd.read_excel(path)
    RELATORIO.setdefault(t, {})["arquivos"] = [path.name]
    RELATORIO[t]["linhas_lidas"] = len(x)
    status = norm_rotulo(x["status"])
    novos = set(status.dropna()) - STATUS_DESCUMPRIMENTO
    if novos:
        avisar(t, f"status fora do dicionario CCEE: {sorted(novos)}")
    inicio = pd.to_datetime(x["InicioMonitDeslig"], errors="coerce").dt.normalize()
    fim = pd.to_datetime(x["FimMonit"], errors="coerce").dt.normalize()
    desligado = status == "DESLIGADO"
    if fim[desligado].notna().any():
        avisar(t, "ha agentes desligados com FimMonit preenchido; revisar a separacao das datas")
    rca = pd.to_numeric(x["rcaUltimo"], errors="coerce").astype("Int64")
    out = pd.DataFrame({
        "cnpj": norm_cnpj(x["CNPJ"].astype("string")),
        "sigla_agente": x["Sigla"],
        "representante": x["Representante"],
        "classe_agente": norm_rotulo(x["Classe"]),
        "tipo_descumprimento": norm_rotulo(x["tiposDescumprimentos"]),
        "caucionado": x["Indic Caucionamento Descumprimento"].notna(),
        "status": status,
        "data_desligamento": inicio.where(desligado),
        "inicio_monitoramento": inicio.where(~desligado),
        "fim_monitoramento": fim,
        "reuniao_cad": rca.where(rca > 0),          # 0 = sem deliberacao do CAd
        "data_inicio": pd.to_datetime(x["dataInicio"], errors="coerce"),
        "previsao_corte": pd.to_datetime(x["previsaoCorte"], errors="coerce").dt.normalize(),
    })
    # Grao nao resolvido: linhas identicas podem ser pendencias distintas do mesmo tipo.
    # Em vez de descartar, numera a ocorrencia dentro de cada grupo identico.
    out["ocorrencia"] = out.groupby(list(out.columns), dropna=False).cumcount() + 1
    out["flag_linha_repetida"] = out.duplicated(list(out.columns.drop("ocorrencia")), keep=False)
    RELATORIO[t]["linhas_identicas_marcadas"] = int((out["ocorrencia"] > 1).sum())
    avisar(t, "grao nao resolvido: linhas identicas marcadas em flag_linha_repetida (ver analise, item 4.11)")
    gravar(out, t)


def operacao_balanceada() -> None:
    t = "fato_operacao_balanceada"
    df = ler_csv(["operacao_balanceada_publica.csv"], ";", t)
    delib = lambda s: pd.to_numeric(s.str.replace(r"\D", "", regex=True), errors="coerce").astype("Int64")
    out = pd.DataFrame({
        "cnpj": norm_cnpj(df["CNPJ"]),
        "sigla_agente": df["SIGLA_AGENTE"],
        "razao_social": df["RAZAO_SOCIAL"],
        "classe_agente": norm_rotulo(df["NOME_CLASSE"]),
        "data_entrada": to_data(df["DATA_ENTRADA_OP"]),
        "reuniao_cad_entrada": delib(df["DELIBERACAO_CAD_ENTRADA"]),
        "status": norm_rotulo(df["STATUS_OPERACAO_BALANCEADA"]),
        "reuniao_cad_saida": delib(df["DELIBERACAO_CAD_SAIDA"]),
        "data_saida": to_data(df["DATA_SAIDA_OP"]),
    })
    gravar(out, t, ["cnpj", "data_entrada"])


ETAPAS = [fator_alavancagem, montante_mcp, consumo, nao_aporte, lista_perfil, ponte_agente,
          lista_agente_associado, pld, url_fa, descumprimento, desligamento, operacao_balanceada]


def main() -> None:
    print(f"origem:  {RAW}\ndestino: {OUT}")
    for etapa in ETAPAS:
        print(f"[{etapa.__name__}]")
        etapa()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "_relatorio_ingestao.json").write_text(
        json.dumps(RELATORIO, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print(f"relatorio: {OUT / '_relatorio_ingestao.json'}")


if __name__ == "__main__":
    main()
