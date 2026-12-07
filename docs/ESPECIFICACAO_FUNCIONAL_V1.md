# Especificação Funcional v1.0 — Protótipo de Monitoramento Prudencial e Triagem Analítica

## 1. Objetivo e Escopo
Especificar as regras de negócio, critérios computacionais de detecção de anomalias, filtros de falsos positivos e trilha de auditoria (*Audit Trail*) de uma prova de conceito independente de vigilância de mercado no Setor Elétrico Brasileiro.

As regras utilizam como referência técnica a **REN ANEEL nº 1.072/2023** (Monitoramento Prudencial), a **REN ANEEL nº 957/2021** (art. 106, na redação da **REN ANEEL nº 1.080/2023** — Regras de Comercialização aplicáveis ao SCL e ordem de ajuste de contratos por insuficiência de garantias financeiras) e a minuta do Submódulo 1.9 em discussão na **Consulta Pública ANEEL nº 017/2026**. Termos como **NAR**, **TENCI** e o **item 3.16** são adotados exclusivamente como referências da minuta em consulta pública, não constituindo norma vigente.

---

## 2. Catálogo de Regras de Negócio (RN-01 a RN-06)

| ID | Regra de Negócio | Base de Referência | Lógica Computacional | Saída / Ação do Sistema |
| :--- | :--- | :--- | :--- | :--- |
| **RN-01** | **Confronto de Consistência Informacional** | Minuta Subm. 1.9, item `3.16`; REN ANEEL nº 1.072/2023 | Cruza `volume_mwm` e `fa_declarado` contra `volume_registrado_ccee` e `fa_calculado` (horizonte `M+0` a `M+6`), tratando explicitamente casos com `PLA <= 0` (`flag_pla_negativo`) e verificando omissão de campos obrigatórios. | Divergência acima do limiar parametrizado (ex.: `> 10%`) ou omissão de envio gera alerta `OMISSAO_INFO`, classificando a progressão (*erro corrigível* vs. *falha reiterada* vs. *ocultação deliberada*). |
| **RN-02** | **Detecção de Operações Circulares e Descolamento Atípico de Preço** | Minuta CP 017/2026 (`Art. 39-A`); CVM nº 62/2022 (ref. NT5 §103) | Constrói grafo direcionado por mês/submercado (`vendedor -> comprador`). Detecta ciclos simples fechados (2 a 5 nós) via `NetworkX` e aplica *z-score* robusto (mediana/MAD) + *Isolation Forest* sobre `preco_mwh_rs` vs. `pld_medio_rs`, verificando concentração em mesma `cnpj_raiz_sintetico`. | Sinaliza indício de `CONDICOES_ARTIFICIAIS` ou `DESCOLAMENTO_PRECO` (liquidez simulada ou transferência artificial de resultado, sem relação com o cálculo oficial do PLD). |
| **RN-03** | **Detector de Registro Tardio e Divergência de Janela** | Regras operacionais de registro no SCL | Calcula `Δt = dt_registro_ccee - dt_negociacao` por ambiente de negociação (`BILATERAL_EXTERNO`, `BALCAO_ORG`, `BOLSA`), monitorando atrasos sistemáticos, registros próximos ao corte mensal e alterações de volume concentradas. | Gera indicador de governança informacional e alimenta `qtd_reincidencias_12m` para subsidiar orientação preventiva. |
| **RN-04** | **Ajuste Proporcional de Contratos & Risco de Contágio no MCP** | REN ANEEL nº 957/2021 (art. 106, redação da REN nº 1.080/2023) | Identifica agentes com `garantia_aportada_rs < garantia_exigida_rs`. Simula o ajuste proporcional sobre contratos de venda (respeitando a ordem de priorização regulatória) e propaga a exposição descoberta às contrapartes compradoras no MCP. | Calcula o impacto financeiro em cascata (efeito dominó), verifica concentração nas 5 maiores contrapartes (`exposicao_top5_pct`) e sinaliza necessidade de avaliação cautelar. |
| **RN-05** | **Trava de Motivação & Separação Indício × Prova** | Proposta P9 (CP 017/2026 — itens `3.20.1` e `3.25.1` da minuta) | Impede promoção automática de alerta estatístico para apuração formal. Exige preenchimento estruturado de `indicio_modelo`, `fatos_observaveis_adic` (que afastem explicações de conduta regular) e `elementos_prova_316`. | Se houver apenas indício estatístico sem fatos adicionais suficientes, direciona o registro para monitoramento contínuo ou **orientação preventiva (`ORIENTACAO_PREVENTIVA`)**. |
| **RN-06** | **Triagem, Roteamento de Fluxo e Controle de Prazos Internos** | Minuta CP 017/2026 (`Art. 39-A` vs. `39-B`, P3) | Classifica o roteamento operacional entre tratativa interna (`TRIAGEM_INTERNA`) e preparação de pacote estruturado de evidências para remessa à autoridade reguladora (`REMESSA_AUTORIDADE_MINUTA`) nos indícios de `OPERACAO_FRAUDULENTA` ou `RISCO_GRAVE`. | Controla `status_fluxo` e `sla_triagem_dias_uteis`, mantendo trilha de auditoria sem automatizar cálculo pecuniário ou juízo sancionador. |

---

## 3. Tratamento de Falsos Positivos e Exceções
Antes de escalar qualquer indício para orientação preventiva ou procedimento formal, o motor aplica **3 filtros de verificação de conduta regular**:
1. **Hedge Intragrupo Legítimo:** Transações entre empresas da mesma `cnpj_raiz_sintetico` não são classificadas como artificiais quando aderentes à faixa de preço de mercado (`|z-score| <= 1,0`) e coerentes com lastro físico compatível.
2. **Erro Operacional Sanado Espontaneamente:** Inconsistências cadastrais ou de registro corrigidas voluntariamente pelo agente antes de qualquer requisição de esclarecimento são sinalizadas como *erro corrigível* sanado tempestivamente.
3. **Volatilidade Sistêmica de PLD:** Desvios de preço ocorridos em períodos de forte estresse operativo no SIN são normalizados contra a dispersão histórica (`desvio_padrao_rs`) do próprio mês e submercado.

---

## 4. Requisitos Não Funcionais (Auditabilidade e Reprodutibilidade)
- **Rastreabilidade de Parâmetros:** Todo alerta gerado em `fato_alertas_psm` registra a versão dos limiares de corte vigentes no momento da execução.
- **Reprodutibilidade:** O gerador sintético e os algoritmos de detecção operam com semente determinística (`random_seed`), garantindo auditoria integral dos resultados e comparação precisa de *precision*, *recall* e *F1-score*.
- **Separação entre Técnica e Juízo:** Nenhum indicador automatizado declara infração ou culpa; o sistema limita-se a organizar fatos observáveis e evidências candidatas para apreciação humana competente.