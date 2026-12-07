# Referências

| Campo | Valor |
|---|---|
| Projeto | `ccee-monitoramento` |
| Escopo | Normas, documentos técnicos e dados usados no pipeline e na especificação |
| Data de referência | 07/12/2026 |

## Marcas de verificação

| Marca | Significado |
|---|---|
| LEI-P | Lido na fonte primária (documento oficial ou página oficial do emissor) |
| LEI-S | Lido em cópia de repositório secundário; texto oficial não conferido |
| [VERIFICAR] | Identificado por citação em outra fonte; não lido. Não sustenta afirmação sem ressalva |
| [OBSERVADO] | Constatado nos dados abertos |

## 1. Atos normativos da ANEEL

| # | Ato | Objeto no projeto | Cópia local | Verificação |
|---|---|---|---|---|
| N1 | REN ANEEL nº 1.072, de 29/08/2023 (publicada em 06/09/2023) | Institui o período sombra do Monitoramento Prudencial; inclui os arts. 135-A a 135-D na REN 957/2021; aprova o Manual de Monitoramento Prudencial como anexo | `REN_1072_2023.pdf` | [VERIFICAR]. Datas e conteúdo conforme NT Conjunta 15/2025, §§ 11 e 12 |
| N2 | REN ANEEL nº 957, de 07/12/2021, texto consolidado até 19/05/2026 | Garantias e ajuste de contratos (art. 106); operação balanceada (arts. 114, 135-C, 135-D); obrigação de declarar (art. 135-B) | `REN_957_2021_consolidada_2026-05-19.pdf` | [VERIFICAR]. Artigos conforme as fontes que os citam |
| N3 | REN ANEEL nº 1.080/2023 | Redação vigente do art. 106 da REN 957/2021 | n/d | [VERIFICAR] |
| N4 | Despacho ANEEL nº 1.804, de 19/05/2026 (DOU de 28/05/2026, seção 1, p. 95) | Cautelar *ex officio* que suspende o art. 135-B da REN 957/2021 para consumidores abaixo de 9 MW médios, até a análise da CP nº 033/2025 ou nova deliberação | `Despacho-1804-2026-Aneel-BR.pdf` | LEI-S, íntegra (cópia de agregador) |

As cópias locais de N1, N2 e N4 vêm de agregador de legislação. Prevalece o texto publicado no DOU e na biblioteca da ANEEL. A consolidação de N2 é de 19/05/2026.

Links oficiais de N1 a N4: [VERIFICAR].

## 2. Documentos técnicos e consultas públicas da ANEEL

| # | Documento | Objeto no projeto | Verificação |
|---|---|---|---|
| T1 | Nota Técnica Conjunta nº 15/2025-SGM-SFF/ANEEL, Processo 48500.904742/2021-32 | §§ 10 a 15: histórico da REN 1.072 e do período sombra. §§ 100 a 103: PLA negativo e PLA declarado zero. § 180: diretrizes de cálculo. §§ 186 a 190: natureza do Manual e ajustes por despacho da SGM. §§ 194 a 198: vigência e encaminhamento à 3ª fase da CP nº 11/2022 | LEI-P, trechos indicados |
| T1-A | Anexo III da NT Conjunta nº 15/2025: Manual de Cálculo do Monitoramento Prudencial (set/2025), elaborado pela CCEE (GESEM/GRPI) | Proposta em consulta pública, sem vigência (NT § 198; vigência plena prevista para 12 meses após a publicação da norma, § 196). Usado apenas como cenário alternativo de calibração | LEI-P, seções 2.3, 4.1 a 4.3 e Anexo I |
| T2 | Consulta Pública ANEEL nº 033/2025 | Condição de término da cautelar de N4 | [VERIFICAR] |
| T3 | Consulta Pública ANEEL nº 017/2026, minuta do Submódulo 1.9 | Referência para a triagem de condutas; minuta sem vigência | [VERIFICAR]. Contribuição própria em `Contribuicoes_CP017_2026.pdf` |

### 2.1 Comparação entre C1 (vigente) e T1-A (proposta)

| Tema | C1: Manual v2023.2.0 | T1-A: proposta set/2025 |
|---|---|---|
| FA com PLA > 0 | max(0; (RWA − RES_FIN) / PLA), Quadro 29 | Igual |
| FA com PLA ≤ 0 | Calculado e não divulgado; mensagem de PLA negativo | (RWA + Passivos − RES_FIN) / (Ativos − Deduções), divulgado com a mensagem |
| Gerador em período pré-operacional | Carência de até 1 ano, com mensagem própria | Sem previsão |
| Consumidores | Declaração mensal para todos | Abaixo de 9 MWm, isentos; de 9 a 80 MWm, declaração simplificada semestral; a partir de 80 MWm, declaração completa mensal |
| Contratos declarados | Totais consolidados e 5 maiores contrapartes | Contratos individualizados, com contraparte, classificação de crédito e garantias |
| RWA_CRED | Zero | Contrapartes e carteira varejista |
| Risco adicional | CVaR ou teste de estresse, a definir, com θ zerado | Teste de estresse, θ = 20%, percentis 1% e 99% |
| Multiplicador anticíclico e limite de referência M | Previstos | Sem previsão |
| PLA | PL menos 8 deduções; balanço auditado, atualização mínima anual | Ativo menos Passivo menos 9 deduções (inclui MtM positiva); balanço trimestral assinado por contador |
| Indicadores adicionais | n/d | FA Contrapartes (interno nos primeiros 12 meses); FA por vértice |
| Divulgação pública | FA e lista de URLs | FA |
| Inalterados | Fator de confiança 95%; λ = 0,95; horizonte M+0 a M+6; composição de RES_FIN (Quadro 27) | Idem |

Até 202611 os dados abertos seguem C1: nenhum FA publicado com PLA negativo, e a mensagem de gerador novo continua em uso [OBSERVADO]. O corte de 9 MW médios em vigor desde 202605 decorre de N4, e não de T1-A.

## 3. Documentos da CCEE

| # | Documento | Data | Objeto no projeto | Verificação |
|---|---|---|---|---|
| C1 | Manual de Monitoramento Prudencial, versão 2023.2.0 (GSEM/GREG) | ago/2023 | Manual aplicado aos dados. Fórmula do FA (Quadros 26 a 29); mensagens de PLA negativo e de gerador pré-operacional (Anexo I) | LEI-P, seções 2.3, 4.1, 4.2 e Anexo I.|
| C2 | Comunicado CO 392/26, "Desobrigação da declaração de agentes consumidores com consumo de até 9 MW médios" | 20/05/2026 | Marco de 202605 (`periodo_desobrigacao_9mw`) | LEI-P |
| C3 | Comunicado CO 005/26, "Fator de Alavancagem: CCEE disponibiliza nova aba para 'Declarar sem operação'" | 06/01/2026 | Hipótese descartada para os FA nulos, que existem desde 202311 | LEI-P |
| C4 | Página Fator de Alavancagem | acesso em 06/12/2026 | Nota da página: agente sem FA calculado e sem observação tem PL igual a zero. Base de `NAO_CALCULAVEL_PL_ZERO` | LEI-P |

| # | Endereço |
|---|---|
| C1 | https://www.ccee.org.br/o/ccee/documentos/CCEE_1113206 |
| C2 | https://www.ccee.org.br/-/co-desobrigacao-da-declaracao-de-agentes-consumidores-com-consumo-de-ate-9-mw-medios |
| C3 | https://www.ccee.org.br/-/co-fator-de-alavancagem-ccee-disponibiliza-nova-aba-para-declarar-sem-operacao- |
| C4 | https://www.ccee.org.br/fator-de-alavancagem |

Em C1, a NT 15/2025 (§ 190) indica que, no período sombra, ajustes no manual podiam ser aprovados por despacho da SGM. Não foi verificado se houve versão posterior à 2023.2.0.

## 4. Dados abertos

Portal de Dados Abertos da CCEE, https://dadosabertos.ccee.org.br/, licença CC-BY-4.0 (exige atribuição). Estrutura, chaves e observações de cada conjunto em `DICIONARIO_DE_DADOS.md`.

| # | Conjunto | Período | Tabela no staging |
|---|---|---|---|
| D1 | `fator_alavancagem` | 2023 a 2026 | `stg_fator_alavancagem_eventos`, `fato_fator_alavancagem` |
| D2 | `montante_mensal_mcp_agente` | 2023 a 2026 | `fato_mcp` |
| D3 | `consumo_mensal_perfil_agente` | 2024 a 2026, sem 202401 | `fato_consumo` |
| D4 | `nao_aporte_garantia_financeira` | 2024 a 2026 | `fato_nao_aporte` |
| D5 | `pld_media_diaria` | 2021 a 2026 | `dim_pld_diario`, `dim_pld_referencia` |
| D6 | `lista_perfil` | 2025 | `dim_perfil`, `dim_agente_ponte` |
| D7 | `lista_agente_associado` | 2025 a 2026 | `dim_agente_associado_mensal` |
| D8 | `url_fator_alavancagem` | 2025 | `dim_url_fator_alavancagem` |
| D9 | Desligamento voluntário e compulsório | 2026 | `fato_desligamento` |
| D10 | Desligamento por descumprimento | extração de 04/12/2026 | `fato_descumprimento` |
| D11 | Operação balanceada | extração pública | `fato_operacao_balanceada` |
| D12 | Boletim de Segurança de Mercado | extração local, origem [VERIFICAR] | complemento de `fato_desligamento` |

## 5. Registro de revisão

| Data | Alteração | Motivo |
|---|---|---|
| 07/12/2026 | O Manual de Cálculo de set/2025 deixou de constar como documento da CCEE em uso e passou a T1-A, proposta sem vigência | A NT 15/2025 (§ 198) o encaminha como anexo de consulta pública; os dados seguem C1 |
| 07/12/2026 | Comentário de `fa_calculado` no DDL corrigido de "(VaR/MtM − Resultado Financeiro) / PLA" para "max(0; (RWA − RES_FIN) / PLA)" | A fórmula anterior não correspondia a nenhum dos dois manuais |
| 07/12/2026 | Descrição de C1 limitada ao verificado: anexo de N1 conforme NT 15/2025; versão exata [VERIFICAR] | Ausência de leitura de N1 e de eventuais despachos da SGM |
