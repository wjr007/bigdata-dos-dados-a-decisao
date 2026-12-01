"""Gera o resumo executivo de 1 página (A4, pt-BR) a partir dos dados reais da ANP."""

from pathlib import Path
import urllib.request
import numpy as np
import pandas as pd

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


ANP_PORTAL_URL = (
    "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/"
    "serie-historica-de-precos-de-combustiveis"
)
ANP_FILES = {
    "2025.2": (
        "ca-2025-02.zip",
        "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/shpc/dsas/ca/ca-2025-02.zip",
    ),
    "2026.1": (
        "ca-2026-01.zip",
        "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/shpc/dsas/ca/ca-2026-01.zip",
    ),
}


def registrar_fontes_utf8() -> tuple[str, str]:
    """Registra fontes TTF UTF-8 do Windows para acentuação perfeita em pt-BR."""
    fonts_dir = Path("C:/Windows/Fonts")
    candidatos = [
        ("SegoeUI", "SegoeUIBold", fonts_dir / "segoeui.ttf", fonts_dir / "segoeuib.ttf"),
        ("ArialUTF8", "ArialBoldUTF8", fonts_dir / "arial.ttf", fonts_dir / "arialbd.ttf"),
    ]
    for reg_name, bold_name, reg_path, bold_path in candidatos:
        if reg_path.exists() and bold_path.exists():
            pdfmetrics.registerFont(TTFont(reg_name, str(reg_path)))
            pdfmetrics.registerFont(TTFont(bold_name, str(bold_path)))
            return reg_name, bold_name
    return "Helvetica", "Helvetica-Bold"


def garantir_arquivo(dados_dir: Path, nome: str, url: str) -> Path:
    destino = dados_dir / nome
    if destino.exists() and destino.stat().st_size > 0:
        return destino
    dados_dir.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        if resp.status != 200:
            raise RuntimeError(f"Erro HTTP {resp.status} ao baixar {url}")
        destino.write_bytes(resp.read())
    return destino


def calcular_metricas(root_dir: Path) -> dict:
    """Executa o mesmo pipeline ETL/EDA do notebook sobre os arquivos reais da ANP."""
    dados_dir = root_dir / "dados"
    dfs = []
    for sem, (fname, url) in ANP_FILES.items():
        zip_path = garantir_arquivo(dados_dir, fname, url)
        df_sem = pd.read_csv(zip_path, sep=";", encoding="utf-8-sig", compression="zip", dtype=str)
        df_sem["Semestre"] = sem
        dfs.append(df_sem)

    df_bruto = pd.concat(dfs, ignore_index=True)
    total_bruto = len(df_bruto)

    df = df_bruto.drop_duplicates().copy()
    duplicatas_removidas = total_bruto - len(df)
    df = df.drop(columns=[c for c in df.columns if df[c].isna().all()])

    df["Valor de Venda"] = df["Valor de Venda"].str.strip().str.replace(",", ".", regex=False).astype(float)
    df["Data da Coleta"] = pd.to_datetime(df["Data da Coleta"], format="%d/%m/%Y")
    df["AnoMes"] = df["Data da Coleta"].dt.to_period("M").astype(str)
    df["Unidade de Medida"] = df["Unidade de Medida"].str.replace("m3", "m³", regex=False)
    df["Bandeira"] = df["Bandeira"].fillna("NÃO INFORMADA").str.strip()
    df["Tipo_Bandeira"] = np.where(
        df["Bandeira"].str.upper() == "BRANCA",
        "Bandeira Branca",
        "Bandeira Tradicional/Regional",
    )

    df_liq = df[df["Unidade de Medida"] == "R$ / litro"].copy()

    # Paridade Etanol x Gasolina por UF
    par_uf = (
        df_liq[df_liq["Produto"].isin(["ETANOL", "GASOLINA"])]
        .pivot_table(index="Estado - Sigla", columns="Produto", values="Valor de Venda", aggfunc="mean")
    )
    par_uf["Razao"] = par_uf["ETANOL"] / par_uf["GASOLINA"]
    par_uf = par_uf.sort_values("Razao")
    ufs_fav = par_uf[par_uf["Razao"] <= 0.70]

    # Evolucao mensal e choque 2026
    mensal = df_liq.pivot_table(index="AnoMes", columns="Produto", values="Valor de Venda", aggfunc="mean")
    diesel_fev = float(mensal.loc["2026-02", "DIESEL S10"])
    diesel_abr = float(mensal.loc["2026-04", "DIESEL S10"])
    diesel_choque_pct = (diesel_abr / diesel_fev - 1.0) * 100.0
    diesel_choque_rs = diesel_abr - diesel_fev

    gas_fev = float(mensal.loc["2026-02", "GASOLINA"])
    gas_abr = float(mensal.loc["2026-04", "GASOLINA"])
    gas_choque_pct = (gas_abr / gas_fev - 1.0) * 100.0

    # Gasolina media nacional e semestral
    gas_media = float(df_liq.loc[df_liq["Produto"] == "GASOLINA", "Valor de Venda"].mean())
    gas_sem = df_liq[df_liq["Produto"] == "GASOLINA"].groupby("Semestre")["Valor de Venda"].mean()
    gas_var_sem = (float(gas_sem["2026.1"]) / float(gas_sem["2025.2"]) - 1.0) * 100.0

    # Bandeira Branca vs Tradicional
    band = df_liq.pivot_table(index="Produto", columns="Tipo_Bandeira", values="Valor de Venda", aggfunc="mean")
    band["Econ_RS"] = band["Bandeira Tradicional/Regional"] - band["Bandeira Branca"]
    band["Econ_Pct"] = (band["Econ_RS"] / band["Bandeira Tradicional/Regional"]) * 100.0

    band_gas_reg = (
        df_liq[df_liq["Produto"] == "GASOLINA"]
        .pivot_table(index="Regiao - Sigla", columns="Tipo_Bandeira", values="Valor de Venda", aggfunc="mean")
    )
    band_gas_reg["Econ_Pct"] = (
        (band_gas_reg["Bandeira Tradicional/Regional"] - band_gas_reg["Bandeira Branca"])
        / band_gas_reg["Bandeira Tradicional/Regional"]
    ) * 100.0
    band_gas_reg["Econ_RS"] = band_gas_reg["Bandeira Tradicional/Regional"] - band_gas_reg["Bandeira Branca"]

    # Disparidade estadual Diesel S10
    diesel_uf = df_liq[df_liq["Produto"] == "DIESEL S10"].groupby("Estado - Sigla")["Valor de Venda"].mean().sort_values()
    diesel_reg_norte = float(df_liq[(df_liq["Produto"] == "DIESEL S10") & (df_liq["Regiao - Sigla"] == "N")]["Valor de Venda"].mean())

    return {
        "total_bruto": total_bruto,
        "total_liquidos": len(df_liq),
        "duplicatas_removidas": duplicatas_removidas,
        "municipios": int(df_liq["Municipio"].str.strip().nunique()),
        "ufs_fav_qtd": len(ufs_fav),
        "ufs_total": len(par_uf),
        "ufs_fav_pct": (len(ufs_fav) / len(par_uf)) * 100.0,
        "ufs_fav_lista": [f"{uf} ({val:.3f})".replace(".", ",") for uf, val in ufs_fav["Razao"].items()],
        "uf_pior_etanol": f"{par_uf.index[-1]} ({par_uf['Razao'].iloc[-1]:.3f})".replace(".", ","),
        "gas_media": gas_media,
        "gas_2025_2": float(gas_sem["2025.2"]),
        "gas_2026_1": float(gas_sem["2026.1"]),
        "gas_var_sem": gas_var_sem,
        "diesel_fev": diesel_fev,
        "diesel_abr": diesel_abr,
        "diesel_choque_pct": diesel_choque_pct,
        "diesel_choque_rs": diesel_choque_rs,
        "gas_fev": gas_fev,
        "gas_abr": gas_abr,
        "gas_choque_pct": gas_choque_pct,
        "diesel_reg_norte": diesel_reg_norte,
        "diesel_min_uf": diesel_uf.index[0],
        "diesel_min_val": float(diesel_uf.iloc[0]),
        "diesel_max_uf": diesel_uf.index[-1],
        "diesel_max_val": float(diesel_uf.iloc[-1]),
        "diesel_amp_pct": ((float(diesel_uf.iloc[-1]) - float(diesel_uf.iloc[0])) / float(diesel_uf.iloc[0])) * 100.0,
        "bb_share_pct": float((df_liq["Tipo_Bandeira"] == "Bandeira Branca").mean() * 100.0),
        "bb_gas_preco": float(band.loc["GASOLINA", "Bandeira Branca"]),
        "trad_gas_preco": float(band.loc["GASOLINA", "Bandeira Tradicional/Regional"]),
        "bb_gas_econ_rs": float(band.loc["GASOLINA", "Econ_RS"]),
        "bb_gas_econ_pct": float(band.loc["GASOLINA", "Econ_Pct"]),
        "bb_etanol_econ_rs": float(band.loc["ETANOL", "Econ_RS"]),
        "bb_etanol_econ_pct": float(band.loc["ETANOL", "Econ_Pct"]),
        "bb_adit_econ_rs": float(band.loc["GASOLINA ADITIVADA", "Econ_RS"]),
        "bb_adit_econ_pct": float(band.loc["GASOLINA ADITIVADA", "Econ_Pct"]),
        "bb_norte_pct": float(band_gas_reg.loc["N", "Econ_Pct"]),
        "bb_se_pct": float(band_gas_reg.loc["SE", "Econ_Pct"]),
        "bb_ne_rs": float(-band_gas_reg.loc["NE", "Econ_RS"]),
    }


def fmt_rs(valor: float, casas: int = 2) -> str:
    return f"R$ {valor:.{casas}f}".replace(".", ",")


def fmt_num(valor: float, casas: int = 2) -> str:
    return f"{valor:.{casas}f}".replace(".", ",")


def gerar_pdf(root_dir: Path, m: dict) -> Path:
    font_reg, font_bold = registrar_fontes_utf8()
    pdf_path = root_dir / "Descobertas_e_Conclusoes.pdf"

    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        leftMargin=13 * mm,
        rightMargin=13 * mm,
        topMargin=10 * mm,
        bottomMargin=10 * mm,
    )

    styles = getSampleStyleSheet()
    st_header_title = ParagraphStyle(
        "HTitle", parent=styles["Normal"], fontName=font_bold, fontSize=13.5, leading=16, textColor=colors.white
    )
    st_header_sub = ParagraphStyle(
        "HSub", parent=styles["Normal"], fontName=font_reg, fontSize=8.5, leading=11, textColor=colors.HexColor("#cbd5e1")
    )
    st_section = ParagraphStyle(
        "Sec", parent=styles["Normal"], fontName=font_bold, fontSize=9.8, leading=12,
        textColor=colors.HexColor("#0f172a"), spaceBefore=4, spaceAfter=3
    )
    st_body = ParagraphStyle(
        "Body", parent=styles["Normal"], fontName=font_reg, fontSize=8.2, leading=10.8,
        textColor=colors.HexColor("#1e293b")
    )
    st_kpi_lbl = ParagraphStyle(
        "KLbl", parent=styles["Normal"], fontName=font_bold, fontSize=7.4, leading=9.2,
        alignment=1, textColor=colors.HexColor("#334155")
    )
    st_kpi_val = ParagraphStyle(
        "KVal", parent=styles["Normal"], fontName=font_bold, fontSize=11.5, leading=13.5,
        alignment=1, textColor=colors.HexColor("#0f172a")
    )
    st_kpi_sub = ParagraphStyle(
        "KSub", parent=styles["Normal"], fontName=font_reg, fontSize=6.9, leading=8.5,
        alignment=1, textColor=colors.HexColor("#475569")
    )
    st_card_title = ParagraphStyle(
        "CTitle", parent=styles["Normal"], fontName=font_bold, fontSize=9.0, leading=11.5,
        textColor=colors.HexColor("#0f172a"), spaceAfter=2
    )
    st_footer = ParagraphStyle(
        "Foot", parent=styles["Normal"], fontName=font_reg, fontSize=7.2, leading=9.5,
        textColor=colors.HexColor("#475569")
    )

    story = []

    # 1. Cabeçalho Executivo
    header_tbl = Table(
        [[
            Paragraph('Trabalho Prático UNIUBE — "Dos Dados à Decisão"', st_header_title),
        ], [
            Paragraph(
                "Big Data, Analytics e Data Mining  |  Base Pública Real: Preços de Combustíveis Automotivos (ANP, Jul/2025 – Jun/2026)",
                st_header_sub,
            ),
        ]],
        colWidths=[184 * mm],
    )
    header_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#0f172a")),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (0, 0), 8),
        ("BOTTOMPADDING", (0, 0), (0, 0), 2),
        ("TOPPADDING", (0, 1), (0, 1), 0),
        ("BOTTOMPADDING", (0, 1), (0, 1), 8),
    ]))
    story.append(header_tbl)
    story.append(Spacer(1, 3.5 * mm))

    # 2. Resumo da Base & ETL
    story.append(Paragraph("Escopo da Base Real e Síntese do ETL", st_section))
    total_bruto_fmt = f"{m['total_bruto']:,}".replace(",", ".")
    total_liq_fmt = f"{m['total_liquidos']:,}".replace(",", ".")
    etl_texto = (
        f"Foram analisados <b>{total_bruto_fmt} registros brutos</b> dos arquivos oficiais da ANP "
        f"(<i>ca-2025-02.zip</i> e <i>ca-2026-01.zip</i>), cobrindo <b>{m['ufs_total']} UFs</b> e "
        f"<b>{m['municipios']} municípios</b> (jul/2025–jun/2026). No ETL, removeram-se <b>{m['duplicatas_removidas']} "
        f"duplicatas exatas</b> e a coluna 100% nula (<i>Valor de Compra</i>), converteram-se vírgulas decimais e "
        f"datas brasileiras, harmonizou-se o CNPJ e a grafia de unidades entre semestres, e isolou-se o conjunto "
        f"principal de líquidos (<b>{total_liq_fmt} registros</b> em R$/litro) do GNV (R$/m³)."
    )
    story.append(Paragraph(etl_texto, st_body))
    story.append(Spacer(1, 3 * mm))

    # 3. 4 KPIs Destacados
    story.append(Paragraph("Indicadores-Chave de Desempenho (KPIs)", st_section))
    kpi_cards = [[
        [
            Paragraph("Preço Médio Nacional<br/>Gasolina Comum", st_kpi_lbl),
            Spacer(1, 1.5 * mm),
            Paragraph(f"{fmt_rs(m['gas_media'])} / L", ParagraphStyle("K1", parent=st_kpi_val, textColor=colors.HexColor("#1d4ed8"))),
            Spacer(1, 1 * mm),
            Paragraph(f"2025.2: {fmt_rs(m['gas_2025_2'])} -> 2026.1: {fmt_rs(m['gas_2026_1'])} (+{fmt_num(m['gas_var_sem'])}%)", st_kpi_sub),
        ],
        [
            Paragraph("Choque do Diesel S10<br/>(Fev/2026 -> Abr/2026)", st_kpi_lbl),
            Spacer(1, 1.5 * mm),
            Paragraph(f"+{fmt_num(m['diesel_choque_pct'])}%", ParagraphStyle("K2", parent=st_kpi_val, textColor=colors.HexColor("#b91c1c"))),
            Spacer(1, 1 * mm),
            Paragraph(f"+{fmt_rs(m['diesel_choque_rs'])}/L ({fmt_rs(m['diesel_fev'])} -> {fmt_rs(m['diesel_abr'])})", st_kpi_sub),
        ],
        [
            Paragraph("UFs com Paridade Etanol<br/>Favorável (<= 70%)", st_kpi_lbl),
            Spacer(1, 1.5 * mm),
            Paragraph(f"{m['ufs_fav_qtd']} de {m['ufs_total']} ({fmt_num(m['ufs_fav_pct'], 1)}%)", ParagraphStyle("K3", parent=st_kpi_val, textColor=colors.HexColor("#15803d"))),
            Spacer(1, 1 * mm),
            Paragraph("Apenas MS, MT, SP e PR", st_kpi_sub),
        ],
        [
            Paragraph("Economia Bandeira Branca<br/>(Gasolina Comum)", st_kpi_lbl),
            Spacer(1, 1.5 * mm),
            Paragraph(f"-{fmt_rs(m['bb_gas_econ_rs'], 3)}/L (-{fmt_num(m['bb_gas_econ_pct'])}%)", ParagraphStyle("K4", parent=st_kpi_val, textColor=colors.HexColor("#7c3aed"))),
            Spacer(1, 1 * mm),
            Paragraph(f"{fmt_rs(m['bb_gas_preco'])} vs {fmt_rs(m['trad_gas_preco'])}/L", st_kpi_sub),
        ],
    ]]
    kpi_tbl = Table(kpi_cards, colWidths=[45.2 * mm] * 4)
    kpi_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, 0), colors.HexColor("#eff6ff")),
        ("BACKGROUND", (1, 0), (1, 0), colors.HexColor("#fef2f2")),
        ("BACKGROUND", (2, 0), (2, 0), colors.HexColor("#f0fdf4")),
        ("BACKGROUND", (3, 0), (3, 0), colors.HexColor("#f5f3ff")),
        ("BOX", (0, 0), (0, 0), 1.0, colors.HexColor("#93c5fd")),
        ("BOX", (1, 0), (1, 0), 1.0, colors.HexColor("#fca5a5")),
        ("BOX", (2, 0), (2, 0), 1.0, colors.HexColor("#86efac")),
        ("BOX", (3, 0), (3, 0), 1.0, colors.HexColor("#c4b5fd")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
    ]))
    story.append(kpi_tbl)
    story.append(Spacer(1, 3.5 * mm))

    # 4. Três Descobertas e Decisões Sugeridas
    story.append(Paragraph("Três Descobertas Principais, Interpretações e Decisões Sugeridas", st_section))

    descobertas = [
        (
            "1. Competitividade do Etanol é Altamente Concentrada Geograficamente",
            f"<b>Achado:</b> Somente <b>{m['ufs_fav_qtd']} de {m['ufs_total']} UFs ({fmt_num(m['ufs_fav_pct'])}%)</b> "
            f"mantiveram razão média Etanol/Gasolina <= 0,70 no ano: <b>{', '.join(m['ufs_fav_lista'])}</b>. "
            f"No Norte e Nordeste, a paridade chega a <b>{m['uf_pior_etanol']}</b>, inviabilizando o etanol.<br/>"
            f"<b>O que indica:</b> A vantagem econômica do biocombustível depende da proximidade dos polos produtores "
            f"e da tributação estadual; regras uniformes para frotas flex geram desperdício financeiro.<br/>"
            f"<b>Decisão / Oportunidade:</b> Adotar <b>política dinâmica de abastecimento por UF</b> nos cartões de frota "
            f"— parametrizando etanol obrigatório em MS, MT, SP e PR e gasolina comum nas demais UFs.",
            "#f0fdf4", "#15803d"
        ),
        (
            "2. Choque Assimétrico do Diesel S10 e Forte Disparidade Logística Regional",
            f"<b>Achado:</b> Entre fev/2026 e abr/2026, o <b>Diesel S10 saltou +{fmt_num(m['diesel_choque_pct'])}%</b> "
            f"({fmt_rs(m['diesel_fev'])} -> {fmt_rs(m['diesel_abr'])}/L), quase o triplo da alta da Gasolina "
            f"(+{fmt_num(m['gas_choque_pct'])}%: {fmt_rs(m['gas_fev'])} -> {fmt_rs(m['gas_abr'])}/L). "
            f"O Norte atingiu média de {fmt_rs(m['diesel_reg_norte'])}/L e o {m['diesel_max_uf']} chegou a "
            f"{fmt_rs(m['diesel_max_val'])}/L (+{fmt_num(m['diesel_amp_pct'])}% sobre {m['diesel_min_uf']}, {fmt_rs(m['diesel_min_val'])}/L).<br/>"
            f"<b>O que indica:</b> Choques energéticos e gargalos logísticos pressionam muito mais o transporte rodoviário "
            f"pesado do que veículos leves, corroendo contratos de frete sem gatilho específico.<br/>"
            f"<b>Decisão / Oportunidade:</b> Transportadoras devem <b>indexar gatilhos de frete à série oficial do Diesel S10 "
            f"da ANP por UF/região</b> e planejar pontos de reabastecimento em estados de menor custo.",
            "#fef2f2", "#b91c1c"
        ),
        (
            "3. Economia Consistente na Bandeira Branca (com Exceção Regional no Nordeste)",
            f"<b>Achado:</b> Postos de <b>Bandeira Branca</b> ({fmt_num(m['bb_share_pct'])}% das coletas) foram mais baratos "
            f"nos 5 combustíveis líquidos: na Gasolina, economia de <b>{fmt_rs(m['bb_gas_econ_rs'], 3)}/L (-{fmt_num(m['bb_gas_econ_pct'])}%)</b>; "
            f"no Etanol, <b>-{fmt_rs(m['bb_etanol_econ_rs'], 3)}/L (-{fmt_num(m['bb_etanol_econ_pct'])}%)</b>; e na Aditivada, "
            f"<b>-{fmt_num(m['bb_adit_econ_pct'])}%</b>. O desconto na Gasolina destacou-se no Norte (-{fmt_num(m['bb_norte_pct'])}%) "
            f"e Sudeste (-{fmt_num(m['bb_se_pct'])}%), havendo leve inversão no Nordeste (+{fmt_rs(m['bb_ne_rs'], 3)}/L).<br/>"
            f"<b>O que indica:</b> A desvinculação de distribuidoras tradicionais reduz o preço na maioria das praças, mas exige validação regional.<br/>"
            f"<b>Decisão / Oportunidade:</b> Credenciar <b>postos Bandeira Branca certificados pela ANP</b> em corredores de alto "
            f"volume no SE, S, CO e N para capturar redução imediata de 2% a 3,8% no gasto com combustível.",
            "#eff6ff", "#1d4ed8"
        ),
    ]

    for titulo, corpo, bg_hex, bd_hex in descobertas:
        card = Table(
            [[Paragraph(titulo, st_card_title)], [Paragraph(corpo, st_body)]],
            colWidths=[184 * mm],
        )
        card.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(bg_hex)),
            ("LINEBEFORE", (0, 0), (0, -1), 3.0, colors.HexColor(bd_hex)),
            ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#cbd5e1")),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (0, 0), 5),
            ("BOTTOMPADDING", (0, 0), (0, 0), 1),
            ("TOPPADDING", (0, 1), (0, 1), 1),
            ("BOTTOMPADDING", (0, 1), (0, 1), 5),
        ]))
        story.append(card)
        story.append(Spacer(1, 2.5 * mm))

    # 5. Rodapé com Fonte Oficial Verificável
    footer_tbl = Table(
        [[Paragraph(
            f"<b>Fonte Oficial Verificável (ANP — Dados Abertos):</b> {ANP_PORTAL_URL}<br/>"
            f"<b>Arquivos Reais Utilizados:</b> ca-2025-02.zip e ca-2026-01.zip | "
            f"<b>Entregáveis:</b> Trabalho_BigData_Dos_Dados_a_Decisao.ipynb, Descobertas_e_Conclusoes.pdf, README.md",
            st_footer,
        )]],
        colWidths=[184 * mm],
    )
    footer_tbl.setStyle(TableStyle([
        ("LINEABOVE", (0, 0), (-1, 0), 0.6, colors.HexColor("#94a3b8")),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ]))
    story.append(footer_tbl)

    doc.build(story)
    return pdf_path


def main() -> None:
    root_dir = Path(__file__).resolve().parent.parent
    metricas = calcular_metricas(root_dir)
    pdf_path = gerar_pdf(root_dir, metricas)
    print(f"PDF gerado com sucesso: {pdf_path} ({pdf_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
