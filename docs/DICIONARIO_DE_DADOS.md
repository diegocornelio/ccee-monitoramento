# Dicionário de dados: Dados Abertos CCEE

| Campo | Valor |
|---|---|
| Fonte | Portal de Dados Abertos da CCEE, https://dadosabertos.ccee.org.br/ |
| Licença | CC-BY-4.0 |
| Escopo | 12 conjuntos lidos por `src/01_ingestao_limpeza.py` |
| Origem das definições | Dicionários publicados no portal, transcritos sem alteração de conteúdo |
| Data de referência | 07/12/2026 |

## Marcas

| Marca | Significado |
|---|---|
| [OBSERVADO] | Constatado nos arquivos durante a ingestão |
| [INFERÊNCIA] | Deduzido do nome ou do conteúdo da coluna; o portal não publica a definição |
| [LACUNA] | Dado ausente na fonte |
| [VERIFICAR] | Ponto em aberto, sem confirmação |

## 1. Catálogo

| # | Conjunto | Arquivo bruto | Atualização (portal) | Tabela no staging | Chave no staging |
|---|---|---|---|---|---|
| 1 | Fator de Alavancagem | `fator_alavancagem_2023..2026.csv` | Semanal (geração e comercialização); mensal (consumo) | `stg_fator_alavancagem_eventos` | `cnpj, codigo_evento` |
| | | | | `fato_fator_alavancagem` | `cnpj, codigo_evento_base` |
| 2 | URL Fator de Alavancagem | `url_fator_alavancagem_2025.csv` | Não informada | `dim_url_fator_alavancagem` | `cnpj, url` |
| 3 | Montante Mensal MCP por Agente | `montante_mensal_mcp_agente_2023..2026.csv` | Não informada | `fato_mcp` | `ano_mes, cod_agente` |
| 4 | Não Aporte de Garantia Financeira | `nao_aporte_garantia_financeira_2024..2026.csv` | Mensal | `fato_nao_aporte` | `ano_mes, cnpj` |
| 5 | Operação Balanceada | `operacao_balanceada_publica.csv` | Não informada | `fato_operacao_balanceada` | `cnpj, data_entrada` |
| 6 | Lista de Perfis | `lista_perfil_2025.csv` | Não informada | `dim_perfil` | `cod_perf_agente` |
| | | | | `dim_agente_ponte` | `cod_agente` |
| 7 | Lista de Agentes Associados | `lista_agente_associado_2025..2026.csv` | Não informada | `dim_agente_associado_mensal` | `ano_mes, cnpj` |
| 8 | Consumo Mensal por Perfil | `consumo_mensal_perfil_agente_2024..2026.csv` | Não informada | `fato_consumo` | `ano_mes, cod_perf_agente` |
| 9 | PLD Média Diária | `pld_media_diaria_20??.csv` | Não informada | `dim_pld_diario` | `data, submercado` |
| | | | | `dim_pld_referencia` | `ano_mes, submercado` |
| 10 | Desligamento por Descumprimento | `descump_04-12-2026.xlsx` | Semanal | `fato_descumprimento` | Sem chave única [OBSERVADO] |
| 11 | Desligamento Voluntário | `desligamento_voluntario_2026.csv` e Boletim de Segurança | Mensal | `fato_desligamento` | `cnpj, data_desligamento, tipo_desligamento` |
| 12 | Desligamento Compulsório | `desligamento_compulsorio_2026.csv` e Boletim de Segurança | Mensal | `fato_desligamento` | `cnpj, data_desligamento, tipo_desligamento` |

## 2. Chaves de ligação

| Chave | Conjuntos | Tratamento no pipeline |
|---|---|---|
| `CNPJ` | 1, 2, 4, 5, 6, 7, 8, 10, 11, 12 | 14 dígitos, sem máscara; valor inválido vira nulo |
| `COD_AGENTE` / `CODIGO_AGENTE` | 3, 6, 8 | Ligação ao CNPJ pela ponte `dim_agente_ponte` |
| `COD_PERF_AGENTE` | 6, 8 | Identifica o perfil; um agente pode ter vários |
| `MES_REFERENCIA` / `MES_DO_EVENTO` | 1, 3, 4, 7, 8, 9 | Formato `AAAAMM`, validado |
| `SUBMERCADO` | 6, 9 | Normalizado para `SE/CO`, `S`, `NE`, `N` |

---

## 3. Monitoramento prudencial

### 3.1 Fator de Alavancagem

Razão entre o risco assumido pelo agente e o seu Patrimônio Líquido Ajustado, calculada a partir de declarações do próprio agente para o mês corrente e os seis seguintes (REN ANEEL nº 1.072/2023). O agente valida e envia o resultado dentro da janela do calendário operacional, e o evento é então ordinário; quem perde o prazo tem o módulo de contratos do CliqCCEE restrito até enviar os dados no evento de regularização, com apuração retroativa.

| Coluna | Tipo | Rótulo | Descrição |
|---|---|---|---|
| SIGLA_AGENTE | text | 40 | Sigla do agente nos sistemas da CCEE |
| NOME_RAZAO_SOCIAL | text | 100 | Razão social registrada |
| CNPJ | text | 40 | CNPJ do agente |
| NOME_CLASSE | text | 40 | Classe atribuída ao agente nos sistemas da CCEE |
| MES_DO_EVENTO | text | AAAAMM | Mês e ano do período |
| CODIGO_EVENTO | text | AAAAMMEPP | AAAA ano; MM mês; E tipo (0 Ordinário, 1 Regularização); PP semana (00 mensal, 01 a 04 semanas 1 a 4) |
| DATA_INICIO_EVENTO | text | DD/MM/AAAA | Início do período de declarações do evento |
| TIPO_EVENTO | text | 40 | Evento Mensal ou Evento Semanal |
| TIPO_CALCULO | text | 40 | Tipo de cálculo realizado no evento |
| FATOR_ALAVANCAGEM | numeric | (10,10) | Fator de alavancagem do agente no evento |
| OBSERVACAO_FATOR_ALAVANCAGEM | text | 100 | Observação sobre o FA em situações específicas |
| FATOR_ALAVANCAGEM_INFORMADO | text | (4) | Indica se o agente cadastrou o FA |
| CATEGORIA_EVENTO | text | 40 | Ordinário ou Regularização |
| DATA_ENVIO_FATOR_ALAVANCAGEM | text | DD/MM/AAAA | Data de envio do FA pelo agente |
| VERSAO_CALCULO | text | 40 | Versão de cálculo usada na apuração |

| Observação | Marca |
|---|---|
| Valores com até 10 casas decimais e máximo de 8.788.099,1100166641. O rótulo `(10,10)` não comporta esses valores; o DDL usa `DECIMAL(18,10)` | [OBSERVADO] |
| `PP = 05` ocorre nos arquivos e não consta do dicionário; corresponde à quinta semana do mês | [OBSERVADO] |
| Duas observações ocorrem: "Agente com patrimônio líquido ajustado negativo" (FA sempre nulo, 51.595 registros consolidados) e "Novo gerador amortizando período operacional" (FA sempre nulo) | [OBSERVADO] |
| FA nulo sem observação, com envio registrado: PL igual a zero, segundo a nota da página pública de FA da CCEE e a NT Conjunta 15/2025 (§§ 100 a 103). Tratado como `NAO_CALCULAVEL_PL_ZERO` | [OBSERVADO] + fonte em REFERENCIAS.md |
| A partir de 202605 o evento mensal cai de cerca de 13 mil para cerca de 380 CNPJs, efeito da desobrigação de consumidores abaixo de 9 MW médios (Despacho ANEEL nº 1.804/2026) | [OBSERVADO] |
| O pipeline une ordinário e regularização por `(cnpj, codigo_evento_base)`; prevalece o valor da regularização | Regra do pipeline |

### 3.2 URL Fator de Alavancagem

Endereço em que o agente divulga o próprio FA, exigido pelo Manual de Monitoramento Prudencial anexo à REN ANEEL nº 1.072/2023.

| Coluna | Tipo | Rótulo | Descrição |
|---|---|---|---|
| DATA_ATUALIZACAO | text | DD/MM/YYYY | Data de atualização do cadastro de URLs |
| CNPJ | text | 40 | CNPJ do agente |
| SIGLA_AGENTE | text | 40 | Sigla do agente nos sistemas da CCEE |
| URL_FATOR_ALAVANCAGEM | text | 100 | Página em que o agente divulga o FA |

| Observação | Marca |
|---|---|
| Pares `(CNPJ, URL)` repetidos; o pipeline mantém o de data mais recente | [OBSERVADO] |

---

## 4. Liquidação e garantias

### 4.1 Montante Mensal MCP por Agente

Valor a liquidar por agente no Mercado de Curto Prazo, por mês de referência.

| Coluna | Tipo | Rótulo | Descrição |
|---|---|---|---|
| MES_REFERENCIA | text | AAAAMM | Mês e ano de referência |
| CODIGO_AGENTE | numeric | (10) | Código numérico do agente nos sistemas da CCEE |
| SIGLA_AGENTE | text | 40 | Sigla do agente nos sistemas da CCEE |
| VALOR_LIQUIDAR | numeric | (10,2) | Valor total a liquidar do agente α no mês m, V_TOT_LIQUI(α,m), em R$ |

| Observação | Marca |
|---|---|
| O conjunto não traz CNPJ; 155 agentes ficam sem correspondência na ponte | [OBSERVADO] |

### 4.2 Não Aporte de Garantia Financeira

Ajustes de volume em contratos de venda ou cessão cujo vendedor não aportou a garantia financeira exigida para o mês, nos termos da REN ANEEL nº 957/2021. A CCEE só efetiva registros cobertos por garantia, geração medida ou compra já validada; na falta de aporte, reduz os montantes registrados até compatibilizá-los com os recursos aportados.

O portal publica apenas nome e tipo das colunas.

| Coluna | Tipo | Rótulo | Descrição | Marca |
|---|---|---|---|---|
| MES_REFERENCIA | numeric | n/d | Mês de referência do ajuste, formato AAAAMM | [INFERÊNCIA] |
| REPRESENTANTE | text | n/d | Agente representante perante a CCEE, quando houver | [INFERÊNCIA] |
| SIGLA_AGENTE | text | n/d | Sigla do agente | [INFERÊNCIA] |
| RAZAO_SOCIAL | text | n/d | Razão social do agente | [INFERÊNCIA] |
| CNPJ_AGENTE | text | n/d | CNPJ do agente | [INFERÊNCIA] |
| CLASSE | text | n/d | Classe do agente na CCEE | [INFERÊNCIA] |
| GARANTIA_CALCULADA | numeric | n/d | Garantia exigida no mês, em R$ | [INFERÊNCIA] |
| GARANTIA_NAO_APORTADA | numeric | n/d | Parcela da garantia exigida não aportada, em R$ | [INFERÊNCIA] |
| MONTANTE_CONTRATO_AJUSTADO | numeric | n/d | Volume de contratos reduzido pelo ajuste | [INFERÊNCIA]; unidade [VERIFICAR] |

### 4.3 Operação Balanceada

Restrição de operação aplicada para conter exposição no MCP. A REN ANEEL nº 957/2021 prevê três hipóteses de enquadramento: desligamento em curso (art. 17, XIII e XIV), não envio de informações do Monitoramento Prudencial (arts. 135-C e 135-D) e risco iminente apontado pelo monitoramento (art. 114). O conjunto contém apenas a terceira hipótese, com deliberação do Conselho de Administração (CAd) da CCEE.

| Coluna | Tipo | Rótulo | Descrição |
|---|---|---|---|
| SIGLA_AGENTE | text | 40 | Sigla do agente nos sistemas da CCEE |
| RAZAO_SOCIAL | text | 100 | Razão social do agente |
| CNPJ | text | 40 | CNPJ do agente |
| NOME_CLASSE | text | 40 | Classe atribuída ao agente |
| DATA_ENTRADA_OP | text | DD/MM/AAAA | Início da restrição, conforme deliberação do CAd |
| DELIBERACAO_CAD_ENTRADA | text | 40 | Número da reunião do CAd que deliberou a entrada |
| STATUS_OPERACAO_BALANCEADA | text | 40 | Em andamento, finalizada ou desligado |
| DELIBERACAO_CAD_SAIDA | text | 40 | Número da reunião do CAd que deliberou a saída ou o desligamento |
| DATA_SAIDA_OP | text | DD/MM/AAAA | Fim da restrição, conforme deliberação do CAd |

---

## 5. Cadastro

### 5.1 Lista de Perfis

Perfis de agente cadastrados na CCEE.

| Coluna | Tipo | Rótulo | Descrição |
|---|---|---|---|
| COD_AGENTE | numeric | (20) | Código numérico do agente |
| SIGLA_AGENTE | text | 40 | Sigla do agente |
| NOME_EMPRESARIAL | text | 40 | Razão social cadastrada na CCEE |
| CNPJ | text | XX.XXX.XXX/0001-XX | CNPJ cadastrado na CCEE |
| COD_PERF_AGENTE | numeric | (20) | Código numérico do perfil |
| SIGLA_PERFIL_AGENTE | text | 40 | Sigla do perfil |
| CLASSE_PERFIL_AGENTE | text | 40 | Autoprodutor, Consumidor Especial, Consumidor Livre, Distribuidor, Gerador, Comercializador, Exportador ou Produtor Independente |
| STATUS_PERFIL | text | 40 | Status de atividade no mês de referência |
| CATEGORIA_AGENTE | text | 40 | Categoria escolhida na adesão |
| SUBMERCADO | text | 40 | N, NE, S ou SE |
| VAREJISTA | text | 40 | Perfil varejista responsável pelas operações do agente |

| Observação | Marca |
|---|---|
| Com o conjunto 6.1, forma a ponte `COD_AGENTE → CNPJ`; as duas fontes coincidem em 100% dos códigos comuns | [OBSERVADO] |

### 5.2 Lista de Agentes Associados

Características dos agentes associados, por mês de extração. CNPJ, razão social e UF seguem o cartão CNPJ da Receita Federal.

| Coluna | Tipo | Rótulo | Descrição |
|---|---|---|---|
| CNPJ | text | 40 | CNPJ do agente |
| MES_REFERENCIA | text | AAAAMM | Mês da extração |
| SIGLA_AGENTE | text | 40 | Sigla do agente |
| RAZAO_SOCIAL | text | 100 | Razão social |
| CLASSE_AGENTE | text | 40 | Classe principal de atividade (mesmos domínios de CLASSE_PERFIL_AGENTE) |
| SITUACAO_COMERCIALIZADOR | text | 40 | Situação da classe de comercializador e manutenções anuais |
| SITUACAO_VAREJISTA | text | 40 | Situação da habilitação de varejista e manutenções anuais |
| ESTADO | text | 2 | UF |
| CATEGORIA_AGENTE | text | 40 | Categoria principal de atuação |
| INDICADOR_VAREJISTA | text | 4 | Sim ou Não |

| Observação | Marca |
|---|---|
| Codificação mista (UTF-8 e CP1252) linha a linha; o pipeline decodifica cada linha | [OBSERVADO] |

---

## 6. Consumo e preço

### 6.1 Consumo Mensal por Perfil

Consumo mensal por perfil de agente.

| Coluna | Tipo | Rótulo | Descrição |
|---|---|---|---|
| MES_REFERENCIA | text | AAAAMM | Mês e ano de referência |
| COD_AGENTE | numeric | (20) | Código numérico do agente |
| NOME_EMPRESARIAL | text | 40 | Razão social cadastrada na CCEE |
| COD_PERF_AGENTE | numeric | (20) | Código numérico do perfil |
| SIGLA_PERFIL_AGENTE | text | 40 | Sigla do perfil |
| CNPJ | text | XX.XXX.XXX/0001-XX | CNPJ cadastrado na CCEE |
| VALOR_TRC | numeric | (10,12) | Consumo total do perfil a, no submercado s e período j, TRC(a,s,j), em MWh |
| VALOR_TGGC | numeric | (10,12) | Consumo da geração do perfil a, no submercado s e período j, TGGC(a,s,j), em MWh |

| Observação | Marca |
|---|---|
| No staging: `consumo_total_mwh` (TRC) e `consumo_geracao_mwh` (TGGC). As duas medidas não se somam | Regra do pipeline |
| O rótulo `(10,12)` tem mais casas decimais que dígitos totais; lido como numérico com até 12 casas | [OBSERVADO] |
| Janeiro de 2024 ausente; o arquivo de 2024 começa em 202402 | [LACUNA] |
| 9.886 linhas com perfil ausente de `lista_perfil_2025`, sem classe atribuída | [OBSERVADO] |

### 6.2 PLD Média Diária

Média diária do PLD por submercado.

| Coluna | Tipo | Rótulo | Descrição |
|---|---|---|---|
| MES_REFERENCIA | text | AAAAMM | Mês e ano de referência |
| SUBMERCADO | text | 40 | SE, S, NE ou N |
| DIA | text | DD/MM/AAAA | Dia de referência |
| PLD_MEDIA_DIA | numeric | (10,2) | Média diária do PLD no submercado s, PLD(s,j), em R$/MWh |

| Observação | Marca |
|---|---|
| Os arquivos trazem o submercado por extenso (SUDESTE, SUL, NORDESTE, NORTE); normalizado para `SE/CO`, `S`, `NE`, `N` | [OBSERVADO] |
| 16 linhas duplicadas exatas no arquivo de 2023, descartadas; valor conflitante interrompe a carga | [OBSERVADO] |
| Dias faltantes em 2021 e 2022, reportados pelo pipeline | [LACUNA] |
| `dim_pld_referencia`: média, mínimo, máximo, desvio-padrão e dias com dado, por mês e submercado | Regra do pipeline |

---

## 7. Desligamentos

### 7.1 Desligamento por Descumprimento

Procedimentos de desligamento por inadimplemento de obrigação, previstos na Convenção de Comercialização. A CCEE instaura o procedimento, o CAd delibera o desligamento se a inadimplência persiste, e o caucionamento ou a regularização podem suspendê-lo.

| Coluna | Tipo | Rótulo | Descrição |
|---|---|---|---|
| SIGLA | text | 40 | Sigla do agente |
| CNPJ | text | 20 | CNPJ do agente |
| CLASSE | text | 40 | Classe do agente |
| STATUS | text | 20 | Desligado; Em andamento; Suspenso (art. 54, REN 957/2021); Suspenso D A/R; Suspenso DJ; Arquivado |
| DATA_DESLIGAMENTO | text | DD/MM/AAAA | Início dos efeitos do desligamento |
| INICIO_MONITORAMENTO | text | DD/MM/AAAA | Início do monitoramento |
| FIM_MONITORAMENTO | text | DD/MM/AAAA | Fim do monitoramento |
| REUNIAO_CAD | text | (10) | Reunião do CAd que deliberou desligamento ou monitoramento |
| SUSPENSAO_DE_FORNECIMENTO | text | DD/MM/AAAA | Data da suspensão do fornecimento |
| TIPOS_DESCUMPRIMENTOS | text | 40 | Ver domínio abaixo |
| CAUCIONAMENTO | text | 20 | Indica se houve caucionamento |
| TIPO_DESLIGAMENTO | text | 40 | Sempre "descumprimento" |
| DATA_PUBLICACAO | text | DD/MM/AAAA | Data de publicação da lista |

Domínio de TIPOS_DESCUMPRIMENTOS: Ajuste de contratos; Certidão de Adimplemento; Contribuição Associativa; Despesas de Leilão; Liquidação de Contas Bandeiras Exportação; Liquidação de Energia de Reserva; Liquidação de Sanções (penalidades/multas); Liquidação do MCP; Liquidação do MVE; Liquidação de Reserva de Capacidade; Outros; Prêmio de Risco Hidrológico.

| Observação | Marca |
|---|---|
| O arquivo usado é um export com nomes de coluna próprios, mapeados para os do dicionário | [OBSERVADO] |
| 5.635 linhas idênticas, mantidas e marcadas com `flag_linha_repetida`; origem não esclarecida | [OBSERVADO] [VERIFICAR] |
| Ocorrem status fora do domínio; o pipeline emite aviso | [OBSERVADO] |
| O dicionário publicado grafa "Liquidação de Eenrgia de Reserva"; corrigido acima | Correção de transcrição |

### 7.2 Desligamento Voluntário

Desligamento a pedido de agente adimplente, com ou sem sucessor, aprovado pelo CAd após validação técnica.

| Coluna | Tipo | Rótulo | Descrição |
|---|---|---|---|
| AGENTE_DESLIGADO | text | 40 | Sigla do agente |
| CNPJ_DESLIGADO | text | 20 | CNPJ do agente desligado |
| CLASSE_DESLIGADO | text | 40 | Classe do agente enquanto associado |
| TIPO_SUCESSAO | text | 40 | Com Sucessão ou Sem Sucessão |
| AGENTE_SUCESSOR | text | 40 | Sigla do sucessor, se houver |
| CNPJ_SUCESSOR | text | 20 | CNPJ do sucessor, se houver |
| CLASSE_SUCESSOR | text | 40 | Classe do sucessor, se houver |
| DATA_DESLIGAMENTO | text | DD/MM/AAAA | Início dos efeitos do desligamento |
| REUNIAO_CAD | numeric | (10) | Reunião do CAd que deliberou |
| TIPO_DESLIGAMENTO | text | 40 | Sempre "voluntário" |

### 7.3 Desligamento Compulsório

Desligamento de agente com outorga revogada pela ANEEL ou que deixou de cumprir requisito essencial de permanência, deliberado pelo CAd.

Colunas idênticas às de 7.2, com duas diferenças: REUNIAO_CAD é `text`, rótulo `10`; TIPO_DESLIGAMENTO é sempre "compulsório".

| Observação (7.1 a 7.3) | Marca |
|---|---|
| `fato_desligamento` reúne os CSVs de 7.2 e 7.3, as abas correspondentes do Boletim de Segurança (`DadosBoletimSeguranca.xlsx`) e os desligados de 7.1 | Regra do pipeline |
| Origem exata do export do Boletim de Segurança | [VERIFICAR] |
