# Monitoramento de Mercado e Risco Prudencial no Setor Elétrico (prova de conceito)

Prova de conceito de vigilância de mercado no Setor Elétrico Brasileiro, construída com **SQL** e **Python** (análise em grafos, detecção de anomalias e simulação de contágio), com painel em **Power BI** previsto para a Fase 4. O projeto toma como referência as regras públicas do Monitoramento Prudencial (**REN ANEEL nº 1.072/2023**), as Regras de Comercialização aplicáveis ao SCL e a ordem de ajuste de contratos por insuficiência de garantias financeiras (**REN ANEEL nº 957/2021, art. 106, na redação da REN ANEEL nº 1.080/2023**) e a minuta do Submódulo 1.9 em discussão na **Consulta Pública ANEEL nº 017/2026** (Processo Sancionador de Monitoramento).

> **Projeto independente.** Este repositório é um trabalho pessoal de estudo e demonstração técnica. Não tem vínculo com a CCEE nem com a ANEEL, não reproduz metodologias, sistemas ou cálculos oficiais e não representa a posição de nenhuma instituição. Termos como NAR, TENCI e o item 3.16 do Submódulo 1.9 vêm da minuta em consulta pública, não de norma vigente.

> **Dados.** Todos os dados individuais de agentes, contratos bilaterais, demonstrações financeiras e alertas deste repositório são **sintéticos**, construídos apenas para validação metodológica. A partir da Fase 2, dados públicos do portal **Dados Abertos da CCEE** (licença CC-BY-4.0) serão usados somente para calibrar parâmetros agregados (histórico de PLD, distribuição do Fator de Alavancagem e montantes de não aporte de garantias).

---

## 1. Objetivo e escopo

A prova de conceito trata de quatro frentes do monitoramento e da segurança de mercado:

1. **Confronto de bases e consistência informacional** (minuta do Submódulo 1.9, item 3.16): cruzamento entre o que é declarado no Monitoramento Prudencial e o que consta no ambiente de contabilização.
2. **Separação entre indício, fato observável e prova:** dossiês analíticos que distinguem alertas estatísticos ou topológicos de explicações compatíveis com conduta regular, úteis tanto para a orientação preventiva quanto para a motivação de um procedimento formal.
3. **Ajuste de contratos e efeito contágio no MCP:** simulação do impacto sobre as contrapartes compradoras quando um agente vendedor deixa de aportar garantias financeiras e tem seus contratos de venda ajustados proporcionalmente, segundo a lógica da ordem de priorização do art. 106 da REN ANEEL nº 957/2021 (redação da REN ANEEL nº 1.080/2023).
4. **Simulação de anomalias e avaliação de detectores:** injeção controlada de cenários sintéticos (operações circulares, preço descolado do PLD de referência, omissão ou registro tardio), com medição de *precision*, *recall* e *F1-score*.

---

## 2. Arquitetura

* **Dados (SQL / SQLite):** modelo relacional com dimensões de referência (`dim_agentes_sinteticos`, `dim_pld_referencia`) e fatos (`fato_contratos_bilaterais`, `fato_prudencial_mcp`, `fato_alertas_psm`), com consultas analíticas em CTEs e *window functions*.
* **Análise e simulação (Python, Fases 2 e 3):** ingestão dos CSVs públicos da CCEE, gerador sintético parametrizado, detecção de ciclos em grafos direcionados (`NetworkX`), detecção de anomalias (`Isolation Forest` e *z-score* robusto) e simulador de propagação de risco no MCP.
* **Apoio à decisão (Power BI, Fase 4):** painéis de Fator de Alavancagem, exposição líquida, risco de contágio e histórico de alertas por agente.
* **Documentação funcional:** regras de negócio (`RN-01` a `RN-06`), filtros de falso positivo e requisitos de auditabilidade.

---

## 3. Referências normativas e fontes de dados

* **Dados Abertos CCEE** (`dadosabertos.ccee.org.br`): conjuntos de Fator de Alavancagem, não aporte de garantias financeiras, operação balanceada, PLD médio diário, montantes do MCP e lista de agentes associados.
* **Marco legal e regulatório:**
  * Lei nº 10.848/2004 (art. 4º, §§ 15 a 19, na redação da Lei nº 15.269/2025);
  * Resolução Normativa ANEEL nº 1.072/2023 (Monitoramento Prudencial);
  * Resolução Normativa ANEEL nº 957/2021 (art. 106, na redação da Resolução Normativa ANEEL nº 1.080/2023 — Regras de Comercialização aplicáveis ao SCL e ajuste de contratos por insuficiência de garantias financeiras);
  * Consulta Pública ANEEL nº 017/2026 (minuta do Submódulo 1.9 e Nota Técnica Conjunta nº 5/2026-SFF-SGM/ANEEL).

---

## 4. Fases

| Fase | Entrega | Estado |
| :--- | :--- | :--- |
| **1. Arquitetura e especificação** | Modelo relacional (`sql/01_ddl_monitoramento_ccee.sql`), especificação funcional (`RN-01` a `RN-06`) e contribuição protocolada na CP 17/2026 | Disponível |
| **2. Dados e corpus sintético** | Ingestão dos dados abertos da CCEE e gerador sintético com injeção controlada de anomalias | Em desenvolvimento |
| **3. Detectores e contágio** | Consultas de auditoria, detecção de ciclos, *Isolation Forest*, simulador de ajuste de contratos, testes automatizados e métricas de validação | Planejado |
| **4. Painel e demonstração** | Painel Power BI e demonstração em vídeo | Planejado |

---

## 5. Estrutura do repositório

```text
.
├── README.md
├── requirements.txt
├── docs/
│   ├── ESPECIFICACAO_FUNCIONAL_V1.md    # Regras RN-01 a RN-06, exceções e auditabilidade
│   └── referencias/
│       └── Contribuicoes_CP017_2026.pdf # Contribuições P1 a P10 protocoladas na CP ANEEL nº 017/2026
├── sql/
│   └── 01_ddl_monitoramento_ccee.sql    # Modelo relacional (agentes sintéticos, PLD, contratos, MCP, alertas)
├── src/                                 # Scripts Python (Fases 2 e 3)
└── powerbi/                             # Painel (Fase 4)
```

---

## 6. Autor

**Diego Henrique Cornélio de Rezende**  
Engenheiro de Computação | Pós-graduado em Engenharia de Software Java  
Pós-graduando em Gestão de Riscos na Comercialização de Energia (Poli-USP/CCEE) e em Data Science, IA e Analytics (USP/ESALQ)  
LinkedIn: https://www.linkedin.com/in/corneliodiego/