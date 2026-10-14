# -*- coding: utf-8 -*-
import os
import sys
from PIL import Image as PILImage
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, PageBreak, HRFlowable
)
from reportlab.pdfgen import canvas

DIR_PATH = r"C:\Users\PC\Antigravity\ss-Mais-Leads-Por-Favor\Passo a passo gerenciador"
OUTPUT_PDF = os.path.join(DIR_PATH, "Passo_a_Passo_Campanha_WhatsApp_Meta_Ads.pdf")

# Custom Canvas for Header, Footer and Dynamic Page Numbers
class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super(NumberedCanvas, self).__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_header_footer(num_pages)
            super(NumberedCanvas, self).showPage()
        super(NumberedCanvas, self).save()

    def draw_header_footer(self, page_count):
        self.saveState()
        self.setFont("Helvetica-Bold", 8)
        self.setFillColor(colors.HexColor("#64748b"))

        # Header (pages > 1)
        if self._pageNumber > 1:
            self.drawString(36, 815, "GUIA PRÁTICO META ADS | PASSO A PASSO WHATSAPP & FORMULÁRIO")
            self.setStrokeColor(colors.HexColor("#e2e8f0"))
            self.setLineWidth(0.75)
            self.line(36, 807, 559, 807)

        # Footer (all pages)
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#64748b"))
        self.drawString(36, 22, "Método Mais Leads, Por Favor • O arroz e feijão que bota dinheiro no bolso")
        page_str = f"Página {self._pageNumber} de {page_count}"
        self.drawRightString(559, 22, page_str)
        self.setStrokeColor(colors.HexColor("#e2e8f0"))
        self.setLineWidth(0.75)
        self.line(36, 32, 559, 32)

        self.restoreState()


def get_scaled_image(img_filename, max_width=515, max_height=200):
    full_path = os.path.join(DIR_PATH, img_filename)
    if not os.path.exists(full_path):
        return None
    with PILImage.open(full_path) as im:
        orig_w, orig_h = im.size
    
    scale_w = max_width / orig_w
    scale_h = max_height / orig_h
    scale = min(scale_w, scale_h, 1.0)
    
    final_w = orig_w * scale
    final_h = orig_h * scale
    
    reportlab_img = Image(full_path, width=final_w, height=final_h)
    
    t = Table([[reportlab_img]], colWidths=[final_w])
    t.setStyle(TableStyle([
        ('BOX', (0,0), (-1,-1), 0.75, colors.HexColor('#cbd5e1')),
        ('TOPPADDING', (0,0), (-1,-1), 1),
        ('BOTTOMPADDING', (0,0), (-1,-1), 1),
        ('LEFTPADDING', (0,0), (-1,-1), 1),
        ('RIGHTPADDING', (0,0), (-1,-1), 1),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f8fafc')),
    ]))
    return t


def build_pdf():
    doc = SimpleDocTemplate(
        OUTPUT_PDF,
        pagesize=A4,
        leftMargin=36,
        rightMargin=36,
        topMargin=40,
        bottomMargin=42
    )

    styles = getSampleStyleSheet()

    # Typography Styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=18,
        leading=23,
        textColor=colors.HexColor('#0f172a'),
        spaceAfter=4
    )

    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#0284c7'),
        spaceAfter=8
    )

    heading2_style = ParagraphStyle(
        'Heading2Custom',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=16,
        textColor=colors.HexColor('#0369a1'),
        spaceBefore=8,
        spaceAfter=4,
        keepWithNext=True
    )

    step_badge_style = ParagraphStyle(
        'StepBadge',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=11,
        leading=15,
        textColor=colors.HexColor('#0f172a'),
        spaceBefore=4,
        spaceAfter=3,
        keepWithNext=True
    )

    body_style = ParagraphStyle(
        'BodyCustom',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=13.5,
        textColor=colors.HexColor('#334155'),
        spaceAfter=4
    )

    bullet_style = ParagraphStyle(
        'BulletCustom',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=13,
        textColor=colors.HexColor('#334155'),
        leftIndent=12,
        firstLineIndent=-8,
        spaceAfter=2.5
    )

    warning_box_style = ParagraphStyle(
        'WarningBox',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=12.5,
        textColor=colors.HexColor('#991b1b')
    )

    tip_box_style = ParagraphStyle(
        'TipBox',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=12.5,
        textColor=colors.HexColor('#065f46')
    )

    story = []

    # =========================================================================
    # PÁGINA 1: CAPA, MENTALIDADE E PASSO 01
    # =========================================================================
    header_table_data = [
        [
            Paragraph("GUIA DEFINITIVO • META ADS PARA INICIANTES", ParagraphStyle('TopTag', fontName='Helvetica-Bold', fontSize=8, textColor=colors.HexColor('#0284c7'), spaceAfter=1)),
            Paragraph("MÉTODO MAIS LEADS", ParagraphStyle('RightTag', fontName='Helvetica-Bold', fontSize=8, textColor=colors.HexColor('#64748b'), alignment=2, spaceAfter=1))
        ],
        [
            Paragraph("Como Criar Sua Campanha de WhatsApp & Formulário no Meta Ads", title_style),
            ""
        ],
        [
            Paragraph("O passo a passo visual e descomplicado do arroz com feijão que realmente coloca dinheiro no seu bolso.", subtitle_style),
            ""
        ]
    ]
    header_table = Table(header_table_data, colWidths=[400, 123])
    header_table.setStyle(TableStyle([
        ('SPAN', (0, 1), (1, 1)),
        ('SPAN', (0, 2), (1, 2)),
        ('LEFTPADDING', (0,0), (-1,-1), 0),
        ('RIGHTPADDING', (0,0), (-1,-1), 0),
        ('TOPPADDING', (0,0), (-1,-1), 0),
        ('BOTTOMPADDING', (0,0), (-1,-1), 0),
    ]))
    story.append(header_table)
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#0284c7'), spaceBefore=2, spaceAfter=8))

    mentalidade_html = (
        "<b>A Mentalidade de Sucesso (O Arroz com Feijão):</b><br/>"
        "Não caia na armadilha de achar que tráfego pago precisa ser complexo para funcionar. "
        "Você não precisa criar dezenas de filtros com interesses ultra específicos. "
        "O nosso foco técnico no gerenciador é apenas <b>Região</b>, <b>Idade</b> e <b>Gênero</b>. "
        "O filtro qualificado quem faz é a sua peça publicitária (o seu vídeo ou imagem). "
        "Siga este roteiro exatamente como está indicado abaixo para ter sua campanha rodando de forma segura e eficiente."
    )
    box_t = Table([[Paragraph(mentalidade_html, tip_box_style)]], colWidths=[523])
    box_t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#ecfdf5')),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#10b981')),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(box_t)
    story.append(Spacer(1, 8))

    story.append(Paragraph("<font color='#0284c7'><b>PASSO 01</b></font> • Acessar o Gerenciador de Anúncios e Clicar em Criar", step_badge_style))
    story.append(Paragraph(
        "Acesse o seu Gerenciador de Anúncios da Meta. Na tela principal, localize o botão verde <b>+ Criar</b>, no canto superior esquerdo da tabela de campanhas, e clique nele.",
        body_style
    ))
    img1 = get_scaled_image("Captura de tela 2026-10-12 161730.png", max_width=515, max_height=190)
    if img1:
        story.append(img1)
    story.append(Spacer(1, 8))

    estrutura_txt = (
        "<b>Entendendo a Estrutura em 3 Etapas:</b><br/>"
        "Toda campanha no Meta Ads é dividida em três níveis fundamentais:<br/>"
        "• <b>1. Campanha:</b> Onde você define o objetivo geral do anúncio (mensagens, leads, etc.).<br/>"
        "• <b>2. Conjunto de Anúncios:</b> Onde você define para quem mostrar (localização, idade, gênero), orçamento e canais.<br/>"
        "• <b>3. Anúncio:</b> A sua peça publicitária final (o criativo em vídeo ou imagem, o texto e o botão de ação)."
    )
    b_est = Table([[Paragraph(estrutura_txt, body_style)]], colWidths=[523])
    b_est.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f1f5f9')),
        ('BOX', (0,0), (-1,-1), 0.75, colors.HexColor('#cbd5e1')),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(b_est)

    # =========================================================================
    # PÁGINA 2: PASSO 02 E PASSO 03
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("<font color='#0284c7'><b>PASSO 02</b></font> • Escolher o Objetivo da Campanha (Engajamento / WhatsApp)", step_badge_style))
    story.append(Paragraph(
        "Após clicar em Criar, abrirá a janela de criação. Mantenha marcada a opção <b>Configuração de campanha manual</b>.<br/>"
        "• Para mandar as pessoas diretamente para o seu WhatsApp, selecione o objetivo <b>Engajamento</b> (indicado para Messenger, Instagram e WhatsApp).<br/>"
        "• Clique no botão azul <b>Continuar</b>.",
        body_style
    ))
    img2 = get_scaled_image("Captura de tela 2026-10-12 161823.png", max_width=515, max_height=180)
    if img2:
        story.append(img2)
    story.append(Spacer(1, 10))

    story.append(Paragraph("<font color='#0284c7'><b>PASSO 03</b></font> • Configurar a Campanha (Nível 1) e Estratégia de Orçamento", step_badge_style))
    story.append(Paragraph(
        "Agora você está dentro da edição da campanha. Aqui faremos duas definições importantes:<br/>"
        "<b>1. Nome da Campanha (Atalho Visual):</b> O campo Nome serve como um atalho visual para você bater o olho na tabela e saber exatamente o que está rodando. "
        "Adote o padrão: <b>[Estratégia ou Operadora] + [Objetivo] + [Data de Criação]</b>.<br/>"
        "<i>Exemplo:</i> Promoção Bradesco Saúde | WhatsApp | 12/10/2026<br/>"
        "<b>2. Orçamento:</b> Em 'Estratégia de orçamento', selecione <b>Orçamento do conjunto de anúncios</b> (assim controlamos a verba em cada público diretamente).<br/>"
        "Feito isso, clique no botão azul <b>Avançar</b> no canto inferior direito.",
        body_style
    ))
    img3 = get_scaled_image("Captura de tela 2026-10-12 161852.png", max_width=515, max_height=180)
    if img3:
        story.append(img3)

    # =========================================================================
    # PÁGINA 3: PASSO 04 E PASSO 05
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("<font color='#0284c7'><b>PASSO 04</b></font> • Configurar o Conjunto de Anúncios e Destino das Mensagens", step_badge_style))
    story.append(Paragraph(
        "No Conjunto de Anúncios, o raciocínio do nome é o mesmo: coloque a identificação do público que você vai atrair (ex: <i>RJ Capital | 25 a 55 anos | WhatsApp</i>).<br/>"
        "Na seção <b>Conversão</b>:<br/>"
        "• Em <b>Local da conversão</b>, escolha <b>Destinos das mensagens</b>.<br/>"
        "• Certifique-se de que a sua <b>Página do Facebook</b> profissional esteja selecionada.",
        body_style
    ))
    img4 = get_scaled_image("Captura de tela 2026-10-12 162141.png", max_width=515, max_height=180)
    if img4:
        story.append(img4)
    story.append(Spacer(1, 10))

    story.append(Paragraph("<font color='#0284c7'><b>PASSO 05</b></font> • Selecionar Exclusivamente o WhatsApp (Destino Manual)", step_badge_style))
    story.append(Paragraph(
        "Role para baixo até a opção <b>Destinos das mensagens</b>. Marque a opção <b>Destino manual</b>.<br/>"
        "• <b>Desmarque</b> o Messenger e o Instagram (a não ser que você queira ativamente responder mensagens por lá também).<br/>"
        "• <b>Mantenha marcado apenas o WhatsApp</b> e confirme se o número correto da sua empresa está selecionado.",
        body_style
    ))
    i5 = get_scaled_image("Captura de tela 2026-10-12 162258.png", max_width=252, max_height=165)
    i6 = get_scaled_image("Captura de tela 2026-10-12 162310.png", max_width=252, max_height=165)
    if i5 and i6:
        t_dest = Table([[i5, i6]], colWidths=[258, 258])
        t_dest.setStyle(TableStyle([
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('LEFTPADDING', (0,0), (-1,-1), 0),
            ('RIGHTPADDING', (0,0), (-1,-1), 0),
            ('TOPPADDING', (0,0), (-1,-1), 0),
            ('BOTTOMPADDING', (0,0), (-1,-1), 0),
        ]))
        story.append(t_dest)

    # =========================================================================
    # PÁGINA 4: PASSO 06 E PASSO 07 (LOCALIZAÇÃO)
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("<font color='#0284c7'><b>PASSO 06</b></font> • Orçamento Diário e Programação da Campanha", step_badge_style))
    story.append(Paragraph(
        "Na seção <b>Custo e período de exibição do anúncio</b>:<br/>"
        "• <b>Orçamento diário:</b> Selecione orçamento diário e defina o valor por dia (ex: R$ 20,00, R$ 30,00 ou R$ 50,00).<br/>"
        "• <b>Data de início:</b> Não mexa no dia e horário, deixe como o sistema já preencheu.<br/>"
        "• <b>Data de término:</b> Selecione a opção <b>Ativa (Veicula até você desativar)</b>. Não defina término. Você terá controle total para ligar e pausar quando quiser.",
        body_style
    ))
    img7 = get_scaled_image("Captura de tela 2026-10-12 162336.png", max_width=515, max_height=175)
    if img7:
        story.append(img7)
    story.append(Spacer(1, 10))

    story.append(Paragraph("<font color='#0284c7'><b>PASSO 07</b></font> • Configuração da Localidade (Cidades e Bairros)", step_badge_style))
    story.append(Paragraph(
        "Na seção <b>Público</b>, vá em <b>Controles</b> e clique no ícone do <b>lápis de edição</b> ao lado de <b>Localizações</b>.<br/>"
        "Pesquise e selecione a cidade, estado ou bairros onde você realmente pode e quer atender (ex: <i>Rio de Janeiro</i>).",
        body_style
    ))
    i8 = get_scaled_image("Captura de tela 2026-10-12 162408.png", max_width=252, max_height=165)
    i9 = get_scaled_image("Captura de tela 2026-10-12 162430.png", max_width=252, max_height=165)
    if i8 and i9:
        t_loc = Table([[i8, i9]], colWidths=[258, 258])
        t_loc.setStyle(TableStyle([
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('LEFTPADDING', (0,0), (-1,-1), 0),
            ('RIGHTPADDING', (0,0), (-1,-1), 0),
            ('TOPPADDING', (0,0), (-1,-1), 0),
            ('BOTTOMPADDING', (0,0), (-1,-1), 0),
        ]))
        story.append(t_loc)

    # =========================================================================
    # PÁGINA 5: ALERTA CRÍTICO DE LOCALIZAÇÃO E PASSO 08 (DADOS DEMOGRÁFICOS)
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("ATENÇÃO CRÍTICA • EVITE JOGAR DINHEIRO FORA NA LOCALIZAÇÃO", ParagraphStyle('WarnHead', fontName='Helvetica-Bold', fontSize=12, leading=16, textColor=colors.HexColor('#b91c1c'), spaceAfter=4)))
    
    alerta_txt = (
        "<b>MUITO IMPORTANTE • DESMARQUE ESTA CAIXA DE SELEÇÃO:</b><br/>"
        "Logo abaixo do mapa de localização existe uma opção que diz:<br/>"
        "<i>'Alcançar mais pessoas com probabilidade de responder aos seus anúncios (nas cidades ou regiões selecionadas)'</i>.<br/>"
        "<b>Você DEVE DESMARCAR essa caixa!</b><br/>"
        "Se essa opção ficar marcada, a Meta vai pegar uma parte do seu orçamento diário para testar e mostrar seus anúncios para pessoas que estão fora da sua região de atuação "
        "(como turistas ou pessoas que apenas pesquisaram sobre a sua cidade). Isso torra sua verba sem gerar vendas locais. Desmarque obrigatoriamente!"
    )
    b_alerta = Table([[Paragraph(alerta_txt, warning_box_style)]], colWidths=[523])
    b_alerta.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#fef2f2')),
        ('BOX', (0,0), (-1,-1), 1.25, colors.HexColor('#ef4444')),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(b_alerta)
    story.append(Spacer(1, 8))

    i10 = get_scaled_image("Captura de tela 2026-10-12 162441.png", max_width=252, max_height=145)
    i11 = get_scaled_image("Captura de tela 2026-10-12 162457.png", max_width=252, max_height=145)
    if i10 and i11:
        t_alerta_imgs = Table([[i10, i11]], colWidths=[258, 258])
        t_alerta_imgs.setStyle(TableStyle([
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('LEFTPADDING', (0,0), (-1,-1), 0),
            ('RIGHTPADDING', (0,0), (-1,-1), 0),
            ('TOPPADDING', (0,0), (-1,-1), 0),
            ('BOTTOMPADDING', (0,0), (-1,-1), 0),
        ]))
        story.append(t_alerta_imgs)
    story.append(Spacer(1, 10))

    story.append(Paragraph("<font color='#0284c7'><b>PASSO 08</b></font> • Dados Demográficos (Idade e Gênero)", step_badge_style))
    story.append(Paragraph(
        "Logo abaixo de Localizações, na seção <b>Sugira um público</b>, clique no link azul <b>Mostrar configurações</b>.<br/>"
        "• <b>Idade:</b> Defina a faixa etária do seu cliente ideal (ex: 25 a 55 anos).<br/>"
        "• <b>Gênero:</b> Escolha Todos, Homens ou Mulheres.<br/>"
        "• <b>Direcionamento Detalhado:</b> Lembre-se: não complique colocando dezenas de interesses. "
        "Mantenha o foco em Região, Idade e Gênero. O seu anúncio filtrará o público qualificado.<br/>"
        "Após definir o público, clique no botão azul <b>Avançar</b> no canto inferior direito.",
        body_style
    ))
    img12 = get_scaled_image("Captura de tela 2026-10-12 162514.png", max_width=515, max_height=165)
    if img12:
        story.append(img12)

    # =========================================================================
    # PÁGINA 6: PASSO 09, PASSO 10 E PASSO 11 (NÍVEL ANÚNCIO)
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("<font color='#0284c7'><b>PASSO 09</b></font> • Configuração do Anúncio (Nível 3) e Identidade", step_badge_style))
    story.append(Paragraph(
        "Agora entramos na terceira etapa: a criação da sua peça publicitária.<br/>"
        "• <b>Nome do Anúncio:</b> Dê um nome que descreva o criativo (ex: <i>Vídeo 01 - Tabela com Valores</i> ou <i>Imagem 01 - Redução de Custos</i>).<br/>"
        "• <b>Identidade:</b> Certifique-se de que a sua <b>Página do Facebook</b> e conta do <b>Instagram</b> estão selecionadas corretamente.",
        body_style
    ))
    img13 = get_scaled_image("Captura de tela 2026-10-12 162936.png", max_width=515, max_height=165)
    if img13:
        story.append(img13)
    story.append(Spacer(1, 8))

    story.append(Paragraph("<font color='#0284c7'><b>PASSO 10 & 11</b></font> • Formato, Criativo (Mídia) e Chamada para Ação", step_badge_style))
    story.append(Paragraph(
        "• <b>Formato:</b> Selecione <b>Imagem ou vídeo único</b>.<br/>"
        "• <b>Atenção:</b> <b>Desmarque</b> a caixa <i>Anúncios com vários anunciantes</i> para o seu anúncio não aparecer misturado com concorrentes.<br/>"
        "• <b>Criativo:</b> Clique em <b>Configurar criativo</b> e escolha <i>Anúncio em imagem</i> ou <i>Anúncio em vídeo</i>.<br/>"
        "• <b>Textos:</b> Preencha o <b>Texto principal</b> (sua copy persuasiva) e o <b>Título</b>.<br/>"
        "• <b>Chamada para ação (Botão):</b> Selecione <b>Enviar mensagem pelo WhatsApp</b>.",
        body_style
    ))
    i14 = get_scaled_image("Captura de tela 2026-10-12 162958.png", max_width=252, max_height=160)
    i15 = get_scaled_image("Captura de tela 2026-10-12 163007.png", max_width=252, max_height=160)
    if i14 and i15:
        t_ad_imgs = Table([[i14, i15]], colWidths=[258, 258])
        t_ad_imgs.setStyle(TableStyle([
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('LEFTPADDING', (0,0), (-1,-1), 0),
            ('RIGHTPADDING', (0,0), (-1,-1), 0),
            ('TOPPADDING', (0,0), (-1,-1), 0),
            ('BOTTOMPADDING', (0,0), (-1,-1), 0),
        ]))
        story.append(t_ad_imgs)

    # =========================================================================
    # PÁGINA 7: PASSO 12 (PUBLICAR) E PASSO 13 (STATUS E CONTROLE)
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("<font color='#0284c7'><b>PASSO 12</b></font> • Publicar a Campanha", step_badge_style))
    story.append(Paragraph(
        "Com todos os campos preenchidos e revisados, clique no botão verde <b>Publicar</b>, no canto inferior direito da tela. "
        "Pronto! A campanha foi enviada para os servidores da Meta.",
        body_style
    ))
    img16 = get_scaled_image("Captura de tela 2026-10-12 163048.png", max_width=515, max_height=130)
    if img16:
        story.append(img16)
    story.append(Spacer(1, 10))

    story.append(Paragraph("<font color='#0284c7'><b>PASSO 13</b></font> • Pós-Publicação: Análise e Controle Liga/Desliga", step_badge_style))
    story.append(Paragraph(
        "<b>Entenda o Status da sua Campanha:</b><br/>"
        "O fato de você ter clicado em 'Publicar' significa que a configuração foi finalizada, mas ela <b>não começa a gastar nem a rodar no mesmo segundo</b>. "
        "A campanha passa primeiro por uma análise automática do Meta Ads para conferência das políticas de publicidade.<br/><br/>"
        "<b>Como Ligar e Pausar a Campanha no Dia a Dia:</b><br/>"
        "Na tabela principal do Gerenciador de Anúncios, observe a coluna <b>Desativado / Ativado</b>:<br/>"
        "• <b>Interruptor Azul:</b> A campanha está aprovada e rodando (ativa).<br/>"
        "• <b>Interruptor Cinza:</b> A campanha está pausada (desativada). Você pode clicar nela a qualquer momento para pausar quando quiser e ligar novamente quando desejar.",
        body_style
    ))
    img17 = get_scaled_image("Captura de tela 2026-10-12 163115.png", max_width=515, max_height=140)
    if img17:
        story.append(img17)

    # =========================================================================
    # PÁGINA 8: DIFERENÇA PARA FORMULÁRIO (LEADS) E CHECKLIST FINAL
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("DIFERENÇA: CAMPANHA DE CAPTURA COM FORMULÁRIO (LEADS)", heading2_style))
    form_info_txt = (
        "<b>Como Funciona a Campanha com Formulário Instantâneo?</b><br/>"
        "A estrutura inteira que você aprendeu acima é <b>exatamente a mesma</b>! As únicas duas diferenças práticas são:<br/><br/>"
        "<b>1. Objetivo Inicial da Campanha:</b><br/>"
        "No Passo 02, em vez de selecionar 'Engajamento', você seleciona o objetivo <b>Leads (Cadastros)</b>.<br/><br/>"
        "<b>2. Criação do Formulário Instantâneo na Etapa de Anúncio:</b><br/>"
        "No Passo 11, além de colocar seu vídeo/imagem e textos, você verá o botão <b>Criar formulário</b>.<br/>"
        "Ao clicar nele, você define as perguntas rápidas para o lead responder (como Nome, WhatsApp, e-mail e perguntas qualificadoras sobre o plano desejado), "
        "e o cliente preenche os dados sem precisar sair do Instagram ou Facebook.<br/><br/>"
        "<b>Quando Usar Cada Uma?</b><br/>"
        "• <b>Campanha de WhatsApp:</b> Ideal para atendimento em tempo real, conversa humana rápida e fechamento dinâmico no 1 a 1.<br/>"
        "• <b>Campanha com Formulário:</b> Ideal para coletar dados qualificados, alimentar uma planilha ou CRM e entrar em contato com uma cotação pré-estruturada."
    )
    b_form = Table([[Paragraph(form_info_txt, body_style)]], colWidths=[523])
    b_form.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f8fafc')),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#0284c7')),
        ('LEFTPADDING', (0,0), (-1,-1), 10),
        ('RIGHTPADDING', (0,0), (-1,-1), 10),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(b_form)
    story.append(Spacer(1, 10))

    story.append(Paragraph("CHECKLIST RÁPIDO ANTES DE PUBLICAR", heading2_style))
    checklist_txt = (
        "<b>✓ Objetivo:</b> Engajamento selecionado (para WhatsApp) ou Leads (para Formulário).<br/>"
        "<b>✓ Nomenclatura:</b> Nome claro e padronizado na Campanha, no Conjunto e no Anúncio.<br/>"
        "<b>✓ Destino:</b> WhatsApp selecionado e número conferido no destino manual.<br/>"
        "<b>✓ Orçamento:</b> Orçamento diário configurado no nível do conjunto.<br/>"
        "<b>✓ Localização:</b> Região exata configurada e <b>caixa de expansão de localidade DESMARCADA</b>.<br/>"
        "<b>✓ Dados Demográficos:</b> Idade e gênero definidos sem complicações de interesses excessivos.<br/>"
        "<b>✓ Anúncio:</b> Criativo carregado, caixa de vários anunciantes desmarcada, copy persuasiva e botão ativo.<br/>"
        "<b>✓ Publicado:</b> Aguardar a análise da Meta e acompanhar a chavinha azul no painel!"
    )
    b_check = Table([[Paragraph(checklist_txt, body_style)]], colWidths=[523])
    b_check.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f0fdf4')),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#22c55e')),
        ('LEFTPADDING', (0,0), (-1,-1), 10),
        ('RIGHTPADDING', (0,0), (-1,-1), 10),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(b_check)

    doc.build(story, canvasmaker=NumberedCanvas)
    print("PDF gerado com sucesso em:", OUTPUT_PDF)

if __name__ == "__main__":
    build_pdf()
