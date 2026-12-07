"""Invariantes do Passo 1 (src/01_ingestao_limpeza.py). Rodar: pytest -q"""
import importlib.util
from pathlib import Path

import pandas as pd
import pytest

_spec = importlib.util.spec_from_file_location(
    "ingestao", Path(__file__).resolve().parents[1] / "src" / "01_ingestao_limpeza.py")
ing = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ing)


# ---------------------------------------------------------------- encoding

def test_linha_utf8_e_cp1252_no_mesmo_arquivo():
    assert ing.decodificar_linha("Comercialização".encode("utf-8")) == "Comercialização"
    assert ing.decodificar_linha("Comercialização".encode("cp1252")) == "Comercialização"


def test_mojibake_simples_e_duplo_corrigidos():
    simples = "Comercialização".encode("utf-8").decode("cp1252")          # 'ComercializaÃ§Ã£o'
    duplo = simples.encode("utf-8").decode("cp1252")
    assert ing.corrigir_mojibake(simples) == "Comercialização"
    assert ing.corrigir_mojibake(duplo) == "Comercialização"


def test_texto_legitimo_com_til_maiusculo_nao_e_alterado():
    assert ing.corrigir_mojibake("CÂMARA DE COMERCIALIZAÇÃO") == "CÂMARA DE COMERCIALIZAÇÃO"
    assert not pd.Series(["CÂMARA DE COMERCIALIZAÇÃO"]).str.contains(ing.MOJIBAKE_RESIDUAL).any()


def test_ultima_linha_truncada_descartada_e_completa_mantida():
    texto = "A;B;C\n1;2;3\n4;5"
    assert ing.remover_linha_truncada(texto, ";") == "A;B;C\n1;2;3\n"
    completo = "A;B;C\n1;2;3\n4;5;6"          # sem quebra final, mas com todos os campos
    assert ing.remover_linha_truncada(completo, ";") == completo


# ----------------------------------------------------------- normalizacao

def test_decimal_em_ponto_preservado():
    s = pd.Series(["-28744505.22", "0.2151845312", None])
    r = ing.to_num(s, "x")
    assert r[0] == pytest.approx(-28744505.22) and r[1] == pytest.approx(0.2151845312)
    assert pd.isna(r[2])


def test_virgula_decimal_falha_em_vez_de_corromper():
    with pytest.raises(ValueError):
        ing.to_num(pd.Series(["1.234,56"]), "x")


@pytest.mark.parametrize("entrada,esperado", [
    ("12.345.678/0001-95", "12345678000195"),   # mascarado (CNPJ ficticio)
    ("1234567000189", "01234567000189"),        # sem zero a esquerda (export Tableau)
    ("98765432000110", "98765432000110"),
])
def test_cnpj_14_digitos(entrada, esperado):
    assert ing.norm_cnpj(pd.Series([entrada]))[0] == esperado


def test_cnpj_invalido_vira_nulo():
    r = ing.norm_cnpj(pd.Series(["-", None, "123456789012345"]))
    assert r.isna().all()


def test_datas_sem_zero_a_esquerda_e_com_hora():
    r = ing.to_data(pd.Series(["9/12/2025", "01/06/2018 00:00:00", "-"]))
    assert r[0] == pd.Timestamp("2025-12-09") and r[1] == pd.Timestamp("2018-06-01") and pd.isna(r[2])


def test_ano_mes_invalido_falha():
    with pytest.raises(ValueError):
        ing.to_ano_mes(pd.Series(["202513"]))


def test_submercado_e_rotulos():
    assert ing.norm_submercado(pd.Series(["SUDESTE", "NORTE", None])).tolist()[:2] == ["SE/CO", "N"]
    assert ing.norm_rotulo(pd.Series(["Consumidor Especial", "Regularização"])).tolist() == \
        ["CONSUMIDOR_ESPECIAL", "REGULARIZACAO"]


# ------------------------------------------------- fator de alavancagem

def _evento(cnpj, codigo, categoria, fa, informado, obs=None, envio="2025-01-10"):
    return {"cnpj": cnpj, "sigla_agente": "X", "razao_social": "X", "classe_agente": "GERADOR",
            "ano_mes": int(codigo[:6]), "codigo_evento": codigo,
            "codigo_evento_base": codigo[:6] + "0" + codigo[7:], "num_evento": int(codigo[7:]),
            "tipo_evento": "SEMANAL", "categoria_evento": categoria,
            "data_inicio_evento": pd.Timestamp("2025-01-06"), "fator_alavancagem": fa,
            "fa_informado": informado, "observacao": obs, "data_envio": pd.Timestamp(envio)}


def test_regularizacao_preenche_ordinario_sem_duplicar():
    ev = pd.DataFrame([
        _evento("1", "202501001", "ORDINARIO", None, False),
        _evento("1", "202501101", "REGULARIZACAO", 0.5, True, envio="2025-03-01"),
        _evento("2", "202501001", "ORDINARIO", 0.1, True),
    ])
    r = ing.consolidar_fator_alavancagem(ev).set_index("cnpj")
    assert len(r) == 2
    assert r.loc["1", "fator_alavancagem"] == 0.5
    assert bool(r.loc["1", "flag_regularizado"]) and not bool(r.loc["1", "informado_no_prazo"])
    assert r.loc["1", "data_envio"] == pd.Timestamp("2025-03-01")
    assert r.loc["2", "situacao_fa"] == "CALCULADO" and not bool(r.loc["2", "flag_regularizado"])


def test_pla_negativo_vem_da_observacao():
    ev = pd.DataFrame([
        _evento("1", "202501000", "ORDINARIO", None, True,
                obs="Agente com patrimônio líquido ajustado negativo"),
        _evento("2", "202501000", "ORDINARIO", None, True),
    ])
    r = ing.consolidar_fator_alavancagem(ev).set_index("cnpj")
    assert bool(r.loc["1", "flag_pla_negativo"]) and r.loc["1", "situacao_fa"] == "PLA_NEGATIVO"
    assert not bool(r.loc["1", "flag_pl_zero"])
    # enviado, sem valor e sem observacao = PL igual a zero (nota da pagina publica da CCEE)
    assert r.loc["2", "situacao_fa"] == "NAO_CALCULAVEL_PL_ZERO" and bool(r.loc["2", "flag_pl_zero"])


def test_pl_zero_separado_de_risco_zero_e_de_nao_informado():
    ev = pd.DataFrame([
        _evento("1", "202501000", "ORDINARIO", 0.0, True),     # risco calculado igual a zero
        _evento("2", "202501000", "ORDINARIO", None, False),   # nunca enviou
        _evento("3", "202501000", "ORDINARIO", None, False),   # enviou por regularizacao, sem valor
        _evento("3", "202501100", "REGULARIZACAO", None, True, envio="2025-03-01"),
    ])
    r = ing.consolidar_fator_alavancagem(ev).set_index("cnpj")
    assert r.loc["1", "situacao_fa"] == "CALCULADO" and r.loc["1", "fator_alavancagem"] == 0.0
    assert r.loc["2", "situacao_fa"] == "NAO_INFORMADO" and not bool(r.loc["2", "flag_pl_zero"])
    assert r.loc["3", "situacao_fa"] == "NAO_CALCULAVEL_PL_ZERO" and bool(r.loc["3", "flag_regularizado"])
    assert r["fator_alavancagem"].isna().sum() == 2          # nulos nunca viram zero


# ------------------------------------------- saidas reais (se ja geradas)

STAGING = ing.OUT


@pytest.mark.skipif(not (STAGING / "fato_fator_alavancagem.parquet").exists(),
                    reason="rode src/01_ingestao_limpeza.py antes")
@pytest.mark.parametrize("tabela,chave", [
    ("stg_fator_alavancagem_eventos", ["cnpj", "codigo_evento"]),
    ("fato_fator_alavancagem", ["cnpj", "codigo_evento_base"]),
    ("fato_mcp", ["ano_mes", "cod_agente"]),
    ("fato_nao_aporte", ["ano_mes", "cnpj"]),
    ("dim_pld_referencia", ["ano_mes", "submercado"]),
])
def test_chaves_unicas_nas_saidas(tabela, chave):
    df = pd.read_parquet(STAGING / f"{tabela}.parquet", columns=chave)
    assert not df.duplicated().any()
