# Monitoramento de Mercado, Risco Prudencial e Esteira PSM (CP ANEEL nº 017/2026)

Prova de Conceito (PoC) voltada à vigilância de mercado no Setor Elétrico Brasileiro, integrando **SQL**, **Python** (análise em grafos, detecção de anomalias e simulação de contágio), **Power BI** e **Especificação Funcional**. O projeto operacionaliza regras públicas de Monitoramento Prudencial (**REN ANEEL nº 1.072/2023**), Ajuste de Contratos no Mercado de Curto Prazo (**REN ANEEL nº 1.080/2023**) e diretrizes em discussão na **Consulta Pública ANEEL nº 017/2026** (Submódulo 1.9 – Processo Sancionador de Monitoramento).

> **Nota de Governança e Sigilo:** Todos os dados individuais de agentes, contratos bilaterais, demonstrações financeiras simuladas e alertas presentes neste repositório são **100% sintéticos**, construídos exclusivamente para validação metodológica e demonstração técnica. Os dados reais utilizados provêm unicamente do portal **Dados Abertos da CCEE** (licença CC-BY-4.0) para calibração macroeconômica e setorial de *benchmarks* (histórico de PLD, distribuição agregada de Fator de Alavancagem e montantes históricos de não aporte de garantias).

---

## 1. Objetivo e Escopo Operacional

A solução endereça quatro frentes centrais da atividade de monitoramento e segurança de mercado:

1. **Confronto de Bases e Consistência Informacional (`Subm. 1.9, item 3.16`):** Cruzamento automatizado entre declarações prudenciais (Fator de Alavancagem e exposições declaradas) e registros efetivos no ambiente de contabilização.
2. **Separação entre Indício, Fato Observável e Prova:** Estruturação de dossiês analíticos que distinguem alertas estatísticos ou topológicos de explicações compatíveis com condutas regulares, subsidiando tanto a **orientação proativa (NAR)** quanto a motivação formal de procedimentos (**TENCI**).
3. **Ajuste de Contratos e Efeito Contágio no MCP (`REN ANEEL nº 1.080/2023`):** Simulação do impacto em cascata sobre contrapartes compradoras quando agentes vendedores deixam de aportar garantias financeiras e sofrem ajuste proporcional nos registros de contratos de venda.
4. **Simulação de Anomalias e Avaliação de Detectores:** Injeção controlada de cenários sintéticos adversariais (operações circulares em grafo, descolamento atípico de preço em relação ao PLD de referência e omissão ou registro tardio) com medição objetiva de *Precision*, *Recall* e *F1-Score*.

---

## 2. Arquitetura da Solução

* **Camada de Dados (`SQL / SQLite`):** Modelagem relacional com separação entre dimensões de referência (`dim_agentes_sinteticos`, `dim_pld_referencia`) e fatos operacionais (`fato_contratos_bilaterais`, `fato_prudencial_mcp`, `fato_alertas_psm`), incluindo suporte a consultas analíticas com CTEs e *Window Functions*.
* **Camada Analítica e Simulação (`Python`):** Pipeline de ingestão dos CSVs públicos da CCEE, gerador sintético parametrizado, detecção de ciclos em grafos direcionados (`NetworkX`), detecção multivariada de anomalias (`Isolation Forest` / *Z-Score* robusto) e simulador de propagação de risco no MCP.
* **Camada de Apoio à Decisão (`Power BI`):** Painéis executivos orientados ao acompanhamento do Fator de Alavancagem, exposição líquida e risco de contágio, dossiê factual por agente (NAR) e controle de SLA/dosimetria da esteira sancionadora.
* **Camada Funcional (`Documentação`):** Especificação formal de regras de negócio (`RN-01` a `RN-06`), filtros de falsos positivos e requisitos de auditabilidade.

---

## 3. Base Normativa e Fontes de Dados

* **Dados Abertos CCEE (`dadosabertos.ccee.org.br`):** `FATOR_ALAVANCAGEM`, `NAO_APORTE_GARANTIA_FINANCEIRA`, `OPERACAO_BALANCEADA_PUBLICA`, `PLD_MEDIA_DIARIA`, `MONTANTE_MENSAL_MCP_AGENTE` e `LISTA_AGENTE_ASSOCIADO`.
* **Marco Legal e Regulatório:**
  * Lei nº 10.848/2004 (art. 4º, §§ 15 a 19, na redação da Lei nº 15.269/2025);
  * Resolução Normativa ANEEL nº 1.072/2023 (Monitoramento Prudencial);
  * Resolução Normativa ANEEL nº 1.080/2023 (Ajuste de Contratos por Insuficiência de Garantias Financeiras);
  * Resolução Normativa ANEEL nº 1.011/2022 e Resolução Normativa ANEEL nº 846/2019;
  * Consulta Pública ANEEL nº 017/2026 (Minuta do Submódulo 1.9 e Nota Técnica Conjunta nº 5/2026-SFF-SGM/ANEEL).

---

## 4. Fases de Desenvolvimento

| Fase | Escopo da Entrega | Estado |
| :--- | :--- | :--- |
| **Fase 1 – Arquitetura e Especificação Funcional** | Modelagem relacional SQL (`sql/01_ddl_monitoramento_ccee.sql`), Especificação Funcional (`RN-01` a `RN-06`) e documento de referência regulatória (`Contribuicoes_CP017_2026.pdf`) | Disponível |
| **Fase 2 – Pipeline CCEE e Corpus Sintético** | Ingestão dos CSVs do portal Dados Abertos CCEE e gerador sintético calibrado com injeção controlada de anomalias (`SQLite`) | Em desenvolvimento |
| **Fase 3 – Detectores Python e Contágio MCP** | Consultas SQL de auditoria, detecção de ciclos em grafos (`NetworkX`), *Isolation Forest*, simulador de corte de contratos e métricas de validação | Planejado |
| **Fase 4 – Power BI e Demonstração Técnica** | Painel `.pbix` (Torre Prudencial e Contágio, Radar de Condutas e Esteira NAR/PSM), capturas em alta resolução e vídeo demonstrativo | Planejado |

---

## 5. Estrutura do Repositório

```text
ccee-monitoramento/
├── .gitignore
├── README.md
├── requirements.txt
├── docs/
│   ├── ESPECIFICACAO_FUNCIONAL_V1.md    # Catálogo de regras (RN-01 a RN-06), exceções e auditabilidade
│   └── referencias/
│       └── Contribuicoes_CP017_2026.pdf # Contribuições P1–P10 protocoladas na CP ANEEL nº 017/2026
├── sql/
│   └── 01_ddl_monitoramento_ccee.sql    # Schema relacional (agentes sintéticos, PLD, contratos, MCP e PSM)
├── src/                                 # Scripts Python (ETL, simulação, grafos e contágio)
└── powerbi/                             # Dashboard executivo (.pbix) e capturas de tela
```

---

## 6. Autor

**Diego Henrique Cornélio de Rezende**  
Engenheiro de Computação | Pós-graduado em Engenharia de Software Java  
Pós-graduando em Gestão de Riscos na Comercialização de Energia (Poli-USP/CCEE) e em Data Science, IA e Analytics (USP/ESALQ)  
LinkedIn: https://www.linkedin.com/in/corneliodiego/