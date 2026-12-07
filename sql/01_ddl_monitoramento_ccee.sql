-- =============================================================================
-- PROJETO: Monitoramento de Mercado e Risco Prudencial (Prova de Conceito)
-- ESCOPO: Modelagem SQL para vigilância de mercado, risco prudencial
--         (REN ANEEL nº 1.072/2023), ajuste de contratos no SCL (REN ANEEL
--         nº 957/2021, art. 106, redação da REN nº 1.080/2023) e triagem
--         inspirada na minuta da CP ANEEL nº 017/2026 (não vigente).
-- NOTA: Dados individuais de agentes, contratos e alertas são 100% sintéticos.
-- =============================================================================

CREATE TABLE dim_agentes_sinteticos (
    id_agente               VARCHAR(40) PRIMARY KEY,
    nome_ficticio           VARCHAR(150) NOT NULL,
    cnpj_raiz_sintetico     CHAR(8) NOT NULL,      -- Identifica grupo econômico / coligadas
    classe_agente           VARCHAR(40) NOT NULL,  -- 'COMERCIALIZADOR', 'GERADOR', 'CONSUMIDOR_LIVRE'
    pla_rs                  DECIMAL(18,2) NOT NULL -- Patrimônio Líquido Ajustado sintético (base FA)
);

CREATE TABLE dim_pld_referencia (
    ano_mes                 CHAR(7) NOT NULL,      -- 'YYYY-MM' (benchmark Dados Abertos CCEE)
    submercado              VARCHAR(10) NOT NULL,  -- 'SE/CO', 'S', 'NE', 'N'
    pld_medio_rs            DECIMAL(12,2) NOT NULL,
    pld_min_rs              DECIMAL(12,2) NOT NULL,
    pld_max_rs              DECIMAL(12,2) NOT NULL,
    desvio_padrao_rs        DECIMAL(12,2),
    PRIMARY KEY (ano_mes, submercado)
);

CREATE TABLE fato_contratos_bilaterais (
    id_contrato             VARCHAR(50) PRIMARY KEY,
    id_vendedor             VARCHAR(40) NOT NULL,
    id_comprador            VARCHAR(40) NOT NULL,
    ambiente_negociacao     VARCHAR(30) NOT NULL,  -- 'BILATERAL_EXTERNO', 'BALCAO_ORG', 'BOLSA'
    submercado              VARCHAR(10) NOT NULL,
    ano_mes_suprimento      CHAR(7) NOT NULL,
    volume_mwm              DECIMAL(14,4) NOT NULL,
    preco_mwh_rs            DECIMAL(12,2) NOT NULL,
    dt_negociacao           TIMESTAMP NOT NULL,
    dt_registro_ccee        TIMESTAMP,             -- NULL indica omissão no confronto (minuta Subm. 1.9, 3.16)
    volume_registrado_ccee  DECIMAL(14,4),         -- Para detectar divergência entre declarado e contabilização
    -- Rótulo de controle (ground truth) para avaliação dos detectores (Precision / Recall)
    flag_anomalia_simulada  INTEGER DEFAULT 0,
    tipo_anomalia_simulada  VARCHAR(50),           -- 'CIRCULAR_WASH', 'DESCOLAMENTO_PRECO', 'OMISSAO_316'
    FOREIGN KEY (id_vendedor) REFERENCES dim_agentes_sinteticos(id_agente),
    FOREIGN KEY (id_comprador) REFERENCES dim_agentes_sinteticos(id_agente)
);

CREATE TABLE fato_prudencial_mcp (
    id_agente               VARCHAR(40) NOT NULL,
    ano_mes                 CHAR(7) NOT NULL,
    -- Monitoramento Prudencial (REN ANEEL nº 1.072/2023 - horizonte M+0 a M+6)
    var_risco_mtm_rs        DECIMAL(18,2) NOT NULL,
    resultado_financeiro_rs DECIMAL(18,2) NOT NULL,
    -- DECIMAL(18,10): o FA real (Dados Abertos CCEE) tem 10 casas decimais e chega a ~8,8 milhões;
    -- DECIMAL(10,4) limitaria a 999.999,9999 e cortaria a cauda usada na calibração sintética.
    fa_declarado            DECIMAL(18,10),
    -- fa_calculado: max(0; (RWA - RES_FIN) / PLA) quando PLA > 0 (Quadro 29 do Manual de Monitoramento Prudencial,
    -- v2023.2.0). RWA = RWA_MER + RWA_CRED + RWA_OPER; RES_FIN = PnL + FIN_PV + receitas ACR (Quadro 27).
    -- Com PLA <= 0, o manual de 2023 calcula o FA, mas não o publica. A proposta de 2025 (Anexo III da NT Conjunta
    -- 15/2025, não vigente) usa (RWA + Passivos - RES_FIN) / (Ativos - Deduções).
    fa_calculado            DECIMAL(18,10),
    flag_pla_negativo       INTEGER DEFAULT 0,     -- 1 quando PLA <= 0: FA não publicado (regra 2023, seguida nos dados até nov/2026)
    exposicao_top5_pct      DECIMAL(5,2),          -- Concentração nas 5 maiores contrapartes
    -- Garantias Financeiras & Ajuste de Contratos (REN nº 957/2021, art. 106, redação REN nº 1.080/2023)
    exposicao_mcp_rs        DECIMAL(18,2) NOT NULL,
    garantia_exigida_rs     DECIMAL(18,2) NOT NULL,
    garantia_aportada_rs    DECIMAL(18,2) NOT NULL,
    pct_ajuste_venda        DECIMAL(5,2) DEFAULT 0.00, -- Corte proporcional de contratos de venda
    flag_inconsistencia_fa  INTEGER DEFAULT 0,
    PRIMARY KEY (id_agente, ano_mes),
    FOREIGN KEY (id_agente) REFERENCES dim_agentes_sinteticos(id_agente)
);

-- Dossiê analítico de triagem, motivação e controle de fluxo (sem cálculo de multa)
CREATE TABLE fato_alertas_psm (
    id_alerta                   VARCHAR(50) PRIMARY KEY,
    id_agente                   VARCHAR(40) NOT NULL,
    ano_mes                     CHAR(7) NOT NULL,
    dt_deteccao                 TIMESTAMP NOT NULL,
    -- Classificação preliminar de conduta e roteamento (referência: minuta CP 017/2026)
    conduta_tipificada          VARCHAR(60) NOT NULL,  -- 'CONDICOES_ARTIFICIAIS', 'DESCOLAMENTO_PRECO', 'OMISSAO_INFO', 'OPERACAO_FRAUDULENTA', 'RISCO_GRAVE'
    roteamento_competencia      VARCHAR(30) NOT NULL,  -- 'TRIAGEM_INTERNA' ou 'REMESSA_AUTORIDADE_MINUTA'
    -- Motivação estruturada: separação entre indício, fato observável e prova
    indicio_modelo              TEXT NOT NULL,
    fatos_observaveis_adic      TEXT NOT NULL,
    elementos_prova_316         TEXT NOT NULL,
    -- Gradação informacional / severidade e histórico operacional (sem fórmula pecuniária)
    nivel_severidade            VARCHAR(15) NOT NULL,  -- 'BAIXO', 'MEDIO', 'ALTO'
    progressao_informacional    VARCHAR(30),           -- 'ERRO_CORRIGIVEL', 'FALHA_REITERADA', 'OCULTACAO_DELIBERADA'
    qtd_reincidencias_12m       INTEGER DEFAULT 0,
    status_fluxo                VARCHAR(30) NOT NULL,  -- 'EM_ANALISE', 'ORIENTACAO_PREVENTIVA', 'AVALIACAO_CAUTELAR', 'ENCAMINHADO_FORMAL', 'ARQUIVADO'
    sla_triagem_dias_uteis      INTEGER DEFAULT 5,     -- Controle operacional de prazo de análise interna
    FOREIGN KEY (id_agente) REFERENCES dim_agentes_sinteticos(id_agente)
);