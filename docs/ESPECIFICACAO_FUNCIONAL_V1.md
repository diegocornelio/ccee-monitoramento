# Especificação Funcional v1.0 - Sistema de Monitoramento Prudencial e Esteira PSM

## 1. Objetivo e Escopo
Especificar as regras de negócio, critérios computacionais de detecção de anomalias, filtros de falsos positivos e trilha de auditoria (*Audit Trail*) de um protótipo de vigilância de mercado alinhado às competências da **CCEE** (Monitoramento Prudencial – **REN nº 1.072/2023**, Ajuste de Contratos no MCP – **REN nº 1.080/2023**) e às diretrizes em discussão na **CP ANEEL nº 017/2026** (Submódulo 1.9).

---

## 2. Catálogo de Regras de Negócio (RN-01 a RN-06)

| ID | Regra de Negócio | Base Regulatória | Lógica Computacional | Saída / Ação do Sistema |
| :--- | :--- | :--- | :--- | :--- |
| **RN-01** | **Confronto de Consistência Informacional** | Subm. 1.9, item `3.16`; REN nº 1.072/2023 | Cruza `volume_mwm` e `fa_declarado` contra `volume_registrado_ccee` e `fa_calculado` (horizonte `M+0` a `M+6`), além de verificar preenchimento de campos obrigatórios. | Divergência acima do limiar parametrizado (ex.: `> 10%`) ou omissão de envio gera alerta `OMISSAO_INFO`, classificando a progressão (*erro corrigível* vs. *falha reiterada* vs. *ocultação*). |
| **RN-02** | **Detecção de Operações Circulares e Descolamento Atípico de Preço** | CP 017/2026 (`Art. 39-A`); CVM 62/22 (ref. NT5 §103) | Constrói grafo direcionado por mês/submercado (`vendedor → comprador`). Detecta ciclos fechados (2 a 5 nós) e aplica *Z-Score* robusto + *Isolation Forest* sobre `preco_mwh_rs` vs. `PLD_MEDIA_DIARIA`, verificando concentração em mesma `cnpj_raiz_sintetico`. | Sinaliza indício de `CONDICOES_ARTIFICIAIS` ou `DESCOLAMENTO_PRECO` (transferência artificial de resultado ou liquidez simulada, sem confundir com a metodologia oficial de cálculo do PLD). |
| **RN-03** | **Detector de Registro Tardio e Divergência de Janela** | Subm. 3.1; Monitoramento Operacional | Calcula `Δt = dt_registro_ccee - dt_negociacao` por ambiente de negociação (`BILATERAL_EXTERNO`, `BALCAO_ORG`, `BOLSA`), monitorando atrasos sistemáticos, registros próximos ao corte mensal e alterações de volume em lote. | Gera indicador de governança informacional e alimenta o histórico comportamental do agente para prevenção de reincidência. |
| **RN-04** | **Ajuste Proporcional de Contratos & Risco de Contágio no MCP** | REN nº 1.080/2023; art. 106 da REN nº 957/2021 | Identifica agentes com `garantia_aportada_rs < garantia_exigida_rs`. Calcula o percentual de corte proporcional sobre contratos de venda e propaga a exposição descoberta às contrapartes compradoras no MCP. | Calcula perda potencial em cascata (efeito dominó), verifica concentração nas 5 maiores contrapartes e avalia gatilho de medida cautelar (`Art. 39-B`). |
| **RN-05** | **Trava de Motivação & Separação Indício × Prova** | CP 017/2026 (Proposta P9 — itens `3.20.1` e `3.25.1`) | Impede promoção automática de alerta estatístico para instauração punitiva. Exige preenchimento estruturado de `indicio_modelo`, `fatos_observaveis_adic` (que afastem conduta regular) e `elementos_prova_316`. | Se apenas houver indício estatístico sem evidência adicional suficiente, direciona para acompanhamento ou **Orientação Proativa / NAR (`3.19.2`)**. |
| **RN-06** | **Roteamento CCEE × ANEEL, SLA e Simulador de Dosimetria** | CP 017/2026 (`Art. 39-A` vs. `39-B`); REN nº 846/2019 | Condutas concretas seguem esteira interna (`CCEE_PSM`); indícios de `OPERACAO_FRAUDULENTA` ou `RISCO_GRAVE` geram pacote estruturado de remessa à ANEEL (`ANEEL_REMESSA`). Controla prazos (5d esclarecimento, 10d defesa, 25d decisão) e simula cenários de multa `(piso + fator · RL) · G · B · D`. | Mantém trilha de auditoria imutável das evidências utilizadas na classificação. |

---

## 3. Tratamento de Falsos Positivos e Exceções
Antes de escalar qualquer indício para NAR ou instauração formal, o motor aplica **3 filtros de verificação de conduta regular**:
1. **Hedge Intragrupo Legítimo:** Transações entre empresas da mesma `cnpj_raiz_sintetico` não são escaladas como artificiais quando aderentes à faixa de preço de mercado (`|Z-Score| ≤ 1,0`) e coerentes com lastro físico de geração/consumo.
2. **Erro Operacional Sanado Espontaneamente:** Inconsistências cadastrais ou de registro corrigidas voluntariamente pelo agente antes de qualquer requisição ou notificação da CCEE são marcadas como *autocorreção tempestiva*, evitando abertura punitiva desproporcional.
3. **Volatilidade Sistêmica de PLD:** Desvios de preço ocorridos em janelas de forte estresse hidrológico/operativo no SIN são normalizados contra a dispersão real do `PLD_MEDIA_DIARIA` do próprio período.

---

## 4. Requisitos Não Funcionais (Auditabilidade)
- **Rastreabilidade de Versão:** Todo alerta gerado armazena a versão dos parâmetros/limiares vigentes no instante da detecção.
- **Reprodutibilidade:** As consultas SQL de confronto (`3.16`) e os scripts Python de grafos utilizam semente determinística (`random_seed`) para auditoria integral dos resultados.