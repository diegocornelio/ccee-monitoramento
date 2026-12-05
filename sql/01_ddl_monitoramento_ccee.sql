-- =============================================================================
-- PROJETO: Monitoramento de Mercado & Esteira PSM (ccee-monitoramento)
-- ESCOPO: Modelagem SQL padrão para vigilância de mercado, risco prudencial
--         (REN 1.072/2023), ajuste de contratos (REN 1.080/2023) e rito CP 017/2026
-- NOTA: Dados individuais de agentes e contratos são 100% sintéticos.
-- =============================================================================

CREATE TABLE dim_agentes_sinteticos (
    id_agente               VARCHAR(40) PRIMARY KEY,
    nome_ficticio           VARCHAR(150) NOT NULL,
    cnpj_raiz_sintetico     CHAR(8) NOT NULL,      -- Identifica grupo econômico / coligadas
    classe_agente           VARCHAR(40) NOT NULL,  -- 'COMERCIALIZADOR', 'GERADOR', 'CONSUMIDOR_LIVRE'
    comercializador_tipo2   INTEGER DEFAULT 0,     -- Fronteira 30 MWm (REN 1.011/2022)
    pla_rs                  DECIMAL(18,2) NOT NULL,-- Patrimônio Líquido Ajustado (base FA)
    rol_12m_rs              DECIMAL(18,2) NOT NULL -- Receita Operacional Líquida 12m (base multa)
);

CREATE TABLE dim_pld_referencia (
    ano_mes                 CHAR(7) NOT NULL,      -- 'YYYY-MM' (Dados Abertos CCEE)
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
    dt_registro_ccee        TIMESTAMP,             -- NULL indica omissão no confronto (Subm. 1.9, 3.16)
    volume_registrado_ccee  DECIMAL(14,4),         -- Para detectar inconsistência entre declarado e CCEE
    -- Rótulo de controle para validação da simulação de fraudes (Precision/Recall)
    flag_anomalia_simulada  INTEGER DEFAULT 0,
    tipo_anomalia_simulada  VARCHAR(50),           -- 'CIRCULAR_WASH', 'DESCOLAMENTO_PRECO', 'OMISSAO_316'
    FOREIGN KEY (id_vendedor) REFERENCES dim_agentes_sinteticos(id_agente),
    FOREIGN KEY (id_comprador) REFERENCES dim_agentes_sinteticos(id_agente)
);

CREATE TABLE fato_prudencial_mcp (
    id_agente               VARCHAR(40) NOT NULL,
    ano_mes                 CHAR(7) NOT NULL,
    -- Monitoramento Prudencial (REN 1.072/2023 - horizonte M+0 a M+6)
    var_risco_mtm_rs        DECIMAL(18,2) NOT NULL,
    resultado_financeiro_rs DECIMAL(18,2) NOT NULL,
    fa_declarado            DECIMAL(10,4),
    fa_calculado            DECIMAL(10,4),         -- (VaR/MtM - Resultado Financeiro) / PLA
    exposicao_top5_pct      DECIMAL(5,2),          -- Concentração nas 5 maiores contrapartes
    -- Garantias Financeiras & Ajuste de Contratos (REN 1.080/2023)
    exposicao_mcp_rs        DECIMAL(18,2) NOT NULL,
    garantia_exigida_rs     DECIMAL(18,2) NOT NULL,
    garantia_aportada_rs    DECIMAL(18,2) NOT NULL,
    pct_ajuste_venda        DECIMAL(5,2) DEFAULT 0.00, -- Corte proporcional de contratos de venda
    flag_inconsistencia_fa  INTEGER DEFAULT 0,
    PRIMARY KEY (id_agente, ano_mes),
    FOREIGN KEY (id_agente) REFERENCES dim_agentes_sinteticos(id_agente)
);

CREATE TABLE fato_alertas_psm (
    id_alerta                   VARCHAR(50) PRIMARY KEY,
    id_agente                   VARCHAR(40) NOT NULL,
    ano_mes                     CHAR(7) NOT NULL,
    dt_deteccao                 TIMESTAMP NOT NULL,
    -- Tipificação e Roteamento (CP 017/2026 - Art. 39-A vs. Art. 39-B)
    conduta_tipificada          VARCHAR(60) NOT NULL,  -- 'CONDICOES_ARTIFICIAIS', 'DESCOLAMENTO_PRECO', 'OMISSAO_INFO', 'OPERACAO_FRAUDULENTA', 'RISCO_GRAVE'
    competencia                 VARCHAR(20) NOT NULL,  -- 'CCEE_PSM' ou 'ANEEL_REMESSA'
    -- Motivação Estruturada (Separação Indício x Fato Observável x Prova)
    indicio_modelo              TEXT NOT NULL,
    fatos_observaveis_adic      TEXT NOT NULL,
    elementos_prova_316         TEXT NOT NULL,
    -- Gradação e Dosimetria (Subm. 1.9 - Minuta + Cenários de Atenuantes/Agravantes)
    gravidade                   VARCHAR(15) NOT NULL,  -- 'LEVE', 'MODERADA', 'GRAVE'
    progressao_informacional    VARCHAR(30),           -- 'ERRO_CORRIGIVEL', 'FALHA_REITERADA', 'OCULTACAO_DELIBERADA'
    fator_g                     DECIMAL(5,2) NOT NULL,
    fator_b_beneficio           DECIMAL(5,2) DEFAULT 1.00,
    fator_d_dano                DECIMAL(5,2) DEFAULT 1.00,
    reincidente_5a              INTEGER DEFAULT 0,
    possui_nar_descumprido      INTEGER DEFAULT 0,     -- +25%
    possui_controles_previos    INTEGER DEFAULT 0,     -- -25%
    autocorrecao_tempestiva     INTEGER DEFAULT 0,     -- -25%
    multa_base_minuta_rs        DECIMAL(18,2),
    multa_cenario_atenuado_rs   DECIMAL(18,2),
    status_rito                 VARCHAR(30) NOT NULL,  -- 'ORIENTACAO_NAR', 'CAUTELAR', 'TENCI_DEFESA', 'DECISAO_25D'
    sla_dias_uteis_restantes    INTEGER DEFAULT 25,
    FOREIGN KEY (id_agente) REFERENCES dim_agentes_sinteticos(id_agente)
);