#!/usr/bin/env python3
"""Generate original, reproducible SVG teaching diagrams (no external artwork)."""
from pathlib import Path
from html import escape
import math

OUT = Path(__file__).resolve().parents[1] / 'public/theory'
OUT.mkdir(parents=True, exist_ok=True)
INK, TEAL, ORANGE, GRAY = '#173542', '#14766e', '#cf4928', '#5d737b'


def text(x, y, value, size=19, color=INK, anchor='start'):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}">{escape(value)}</text>'


def line(x1, y1, x2, y2, color=INK, dash=False, width=3):
    return f'<path d="M{x1},{y1} L{x2},{y2}" fill="none" stroke="{color}" stroke-width="{width}"'+(' stroke-dasharray="7 6"' if dash else '')+'/>'


def rect(x, y, w, h, fill='#e8f3ef', stroke=TEAL):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'


def box(x, y, w, labels, h=64):
    if isinstance(labels, str):
        labels = [labels]
    return rect(x, y, w, h)+''.join(text(x+w/2, y+h/2+7+(i-(len(labels)-1)/2)*23, label, 18, anchor='middle') for i, label in enumerate(labels))


def arrow(x1, y1, x2, y2, color=INK):
    return f'<path d="M{x1},{y1} L{x2},{y2}" stroke="{color}" stroke-width="2.5" fill="none" marker-end="url(#arrow)"/>'


def curve(points, color=TEAL, width=3, dash=False):
    return '<polyline points="'+' '.join(f'{x:.2f},{y:.2f}' for x,y in points)+f'" fill="none" stroke="{color}" stroke-width="{width}"'+(' stroke-dasharray="7 6"' if dash else '')+'/>'


def save(name, title, content, height=380):
    svg=f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 {height}" role="img" aria-labelledby="title desc">
<title id="title">{escape(title)}</title><desc id="desc">Авторская учебная схема. Подробное объяснение приведено в тексте урока.</desc>
<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0 0L10 5L0 10Z" fill="{INK}"/></marker></defs>
<rect width="800" height="{height}" rx="12" fill="#fffefa"/>
<g font-family="Arial, DejaVu Sans, sans-serif">{text(28,36,title,23)}{content}</g></svg>'''
    (OUT/f'{name}.svg').write_text(svg)


def main():
    s=text(35,77,'Во времени: напряжение U(t)')+line(65,150,750,150,GRAY)+line(65,95,65,210,GRAY)
    s+=curve([(65+x,150-48*math.sin(2*math.pi*x/260)) for x in range(660)])
    s+=arrow(65,222,325,222)+text(195,248,'один период T',anchor='middle')
    s+=text(35,289,'В спектре идеальной непрерывной синусоиды: одна частота')+line(65,355,750,355,GRAY)+line(345,355,345,303,ORANGE, width=5)+text(360,322,'f = 1/T')
    save('waves','Время и частота — разные представления',s,390)

    s=''
    for y,label,mode in [(116,'AM','both'),(221,'USB','upper'),(326,'LSB','lower')]:
        s+=text(30,y,label,22)+line(130,y,750,y,GRAY)
        if mode in ('both','lower'):
            s+=f'<path d="M230 {y} L230 {y-50} L380 {y-15} L380 {y}Z" fill="#cde6df" stroke="{TEAL}" stroke-width="2"/>'
        if mode in ('both','upper'):
            s+=f'<path d="M440 {y} L440 {y-15} L590 {y-50} L590 {y}Z" fill="#ffe0d4" stroke="{ORANGE}" stroke-width="2"/>'
        s+=line(410,y,410,y-64,INK,mode!='both')+text(410,y+25,'f₀',anchor='middle')
        if mode=='both':
            s+=text(302,y+25,'f₀ − F',17,anchor='middle')+text(520,y+25,'f₀ + F',17,anchor='middle')
    save('sidebands','Боковые полосы относительно несущей',s,375)

    s=text(32,82,'β = 2; F = 3 кГц; Δf = 6 кГц')+line(65,175,740,175,GRAY)
    for x,label in [(115,'29491'),(210,'29494'),(400,'29500'),(590,'29506'),(685,'29509')]:
        s+=line(x,163,x,187,GRAY)+text(x,217,label,18,anchor='middle')
    s+=rect(210,109,380,34,'#cde6df')+text(400,133,'мгновенная частота: ±6 кГц',17,anchor='middle')
    s+=rect(115,253,570,38,'#ffe0d4',ORANGE)+text(400,279,'по Карсону: B ≈ 18 кГц',19,anchor='middle')
    s+=text(400,333,'Ось частоты в кГц; края спектра FM условны',18,GRAY,anchor='middle')
    save('fm-bandwidth','Девиация не равна ширине спектра',s)

    s=text(40,77,'Линия — исходный сигнал; точки — отсчёты после округления')
    for y in range(120,321,40):
        s+=line(70,y,740,y,'#cfdbd9',True,1)
    s+=curve([(70+x,220-88*math.sin(x/100)) for x in range(660)],GRAY,2)
    for x in range(0,660,45):
        y=220-round(88*math.sin(x/100)/40)*40
        s+=line(70+x,220,70+x,y,TEAL,width=2)+f'<circle cx="{70+x}" cy="{y}" r="5" fill="{ORANGE}"/>'
    s+=text(40,360,'Шаг по времени — дискретизация; шаг по уровню — квантование',18)
    save('sampling','Два измерения точности АЦП',s,390)

    s=line(80,220,745,220,GRAY)+curve([(80+x,220-100*math.sin(2*math.pi*x/300)) for x in range(650)])
    s+=line(80,120,740,120,ORANGE,True,2)+line(80,149.3,740,149.3,GRAY,True,2)
    s+=text(85,100,'Uпик = 310 В',19,ORANGE)+text(450,82,'Uдейств ≈ 220 В',19,GRAY)
    s+=text(88,355,'Для синусоиды: Uдейств = Uпик / √2; размах = 2·Uпик',19)
    save('rms','Амплитуда и действующее значение',s)

    s=text(55,88,'Последовательно: ток общий')+line(55,150,370,150)+rect(125,130,65,40)+rect(235,130,65,40)+text(155,157,'R₁',anchor='middle')+text(267,157,'R₂',anchor='middle')
    s+=text(430,88,'Параллельно: напряжение общее')+line(430,150,475,150)+line(475,115,475,200)+line(475,115,690,115)+line(475,200,690,200)+line(690,115,690,200)+line(690,150,740,150)
    s+=rect(550,95,65,40)+rect(550,180,65,40)+text(582,122,'R₁',anchor='middle')+text(582,207,'R₂',anchor='middle')
    s+=text(55,262,'R и L: складываются')+text(55,297,'C: обратное сложение')+text(430,262,'R и L: обратное сложение')+text(430,297,'C: складываются')+text(400,352,'Для L — при отсутствии взаимной магнитной связи',17,GRAY,anchor='middle')
    save('connections','Сначала определите соединение узлов',s)

    s=line(65,305,745,305,GRAY)+line(65,92,65,305,GRAY)
    for spread,color in [(50,TEAL),(125,ORANGE)]:
        s+=curve([(65+x,305-185/math.sqrt(1+((x-330)/spread)**2)) for x in range(650)],color)
    s+=text(100,95,'Нормированная амплитуда',18)+text(665,335,'Частота',18)+text(395,333,'f₀',anchor='middle')
    s+=text(465,101,'Выше Q — уже полоса',18,TEAL)+text(468,128,'Ниже Q — шире полоса',18,ORANGE)
    s+=line(345,174,445,174,TEAL,True,2)+text(393,198,'Δf',17,TEAL,anchor='middle')
    save('resonance','Полоса контура: Δf = f₀ / Q',s)

    s=''
    for i,(label,shape) in enumerate([('ФНЧ',[(0,0),(90,0),(140,70),(230,70)]),('ФВЧ',[(0,70),(90,70),(140,0),(230,0)]),('Полосовой',[(0,70),(50,70),(80,0),(155,0),(185,70),(230,70)]),('Режекторный',[(0,0),(50,0),(80,70),(155,70),(185,0),(230,0)])]):
        x=80+(i%2)*380; y=120+(i//2)*165
        s+=text(x,y-32,label,20)+line(x-10,y+83,x+270,y+83,GRAY)+line(x-10,y-12,x-10,y+83,GRAY)
        s+=curve([(x+a,y+b) for a,b in shape],TEAL)+text(x+260,y+108,'f',18)
    save('filters','Идеализированные полосы пропускания',s,425)

    s=line(70,310,745,310,GRAY)+line(70,80,70,310,GRAY)
    s+=curve([(70+x,310-215*math.exp(-x/130)) for x in range(650)])
    for x,label in [(70,'0'),(200,'τ = 5 с'),(330,'10'),(460,'15'),(590,'20'),(720,'25')]:
        s+=text(x,340,label,17,anchor='middle')
    s+=line(200,310,200,231,ORANGE,True,2)+line(70,231,200,231,ORANGE,True,2)
    s+=text(88,82,'3000 В',18)+text(217,224,'≈1104 В через 5 с',19,ORANGE)+text(390,113,'U(t) = U₀ · e^(−t/RC)',21)
    save('discharge','Отключённый конденсатор хранит энергию',s)

    s=''
    for x,label in [(30,['Входной','фильтр / УВЧ']),(185,'Смеситель'),(340,['Фильтр','и УПЧ']),(495,'Детектор'),(650,'УНЧ')]:
        s+=box(x,138,125,label)
        if x<650:s+=arrow(x+125,170,x+151,170)
    s+=box(185,260,125,'Гетеродин')+arrow(247,260,247,205)+text(268,242,'fг',17)
    s+=text(93,115,'радиочастота',16,anchor='middle')+text(403,115,'постоянная ПЧ',16,anchor='middle')+text(710,115,'звук',16,anchor='middle')
    save('receiver','Перенос частоты, усиление, демодуляция',s)

    s=box(28,88,128,['Опорный','генератор'])+box(216,88,154,['Фазовый','детектор'])+box(429,88,118,'Фильтр')+box(613,88,154,['Управляемый','генератор'])
    for a,b in [(156,212),(370,425),(547,609)]:s+=arrow(a,120,b,120)
    s+=box(407,259,175,'Делитель N')+line(690,154,690,291)+arrow(690,291,586,291)+line(407,291,293,291)+arrow(293,291,293,156)
    s+=text(722,217,'fвыход',18,anchor='middle')+text(400,353,'fвыход / N сравнивается с опорой',19,anchor='middle')
    save('pll','ФАПЧ: частота удерживается обратной связью',s)

    s=line(60,210,750,210,GRAY)
    for x,label,freq,color in [(180,'Полезный','14060 кГц',TEAL),(400,'Гетеродин','22060 кГц',GRAY),(620,'Зеркальный','30060 кГц',ORANGE)]:
        s+=line(x,210,x,130,color,width=4)+text(x,105,label,20,color,anchor='middle')+text(x,240,freq,19,anchor='middle')
    s+=arrow(184,285,395,285)+arrow(405,285,617,285)+text(290,319,'8000 кГц',19,anchor='middle')+text(510,319,'8000 кГц',19,anchor='middle')
    save('image-channel','Одинаковая разность — одна ПЧ',s)

    s=''
    for y,name,labels in [(98,'CW',['Генератор','Ключевание','Усилитель']),(203,'SSB',['Балансный','Фильтр SSB','Линейный УМ']),(308,'FM',['Генератор','FM-модулятор','Усилитель'])]:
        s+=text(26,y+39,name,23)
        for i,label in enumerate(labels):
            x=113+i*220
            s+=box(x,y,183,label)
            if i<2:s+=arrow(x+183,y+32,x+216,y+32)
    save('transmitters','Разные способы сформировать радиосигнал',s,400)

    s=box(30,144,172,'Передатчик')+box(298,144,164,'КСВ-метр')+box(586,144,181,'Антенна')
    s+=arrow(203,165,294,165)+arrow(463,165,582,165)+arrow(582,190,466,190,ORANGE)+arrow(294,190,207,190,ORANGE)
    s+=text(400,106,'Падающая мощность →',21,TEAL,anchor='middle')+text(400,258,'← Отражённая мощность',21,ORANGE,anchor='middle')
    s+=text(400,321,'КСВ = 1: нет отражения; КСВ = 3: отражается 25%',19,anchor='middle')
    save('swr','Измерение согласования в линии',s)

    s=line(90,187,384,187,INK,width=6)+line(416,187,710,187,INK,width=6)+line(384,187,384,230)+line(416,187,416,230)
    s+=curve([(90+x,187-95*math.sin(math.pi*x/620)) for x in range(621)],TEAL)
    s+=curve([(90+x,187+75*abs(math.cos(math.pi*x/620))) for x in range(621)],ORANGE)
    s+=text(400,73,'Максимум тока в центре',20,TEAL,anchor='middle')+text(400,300,'Максимумы напряжения у концов',20,ORANGE,anchor='middle')
    s+=text(400,347,'Полная электрическая длина ≈ λ/2',19,anchor='middle')
    save('dipole','Полуволновый диполь с питанием в центре',s)

    s=line(55,292,750,292,TEAL,width=5)+line(55,100,750,100,GRAY,True,2)+text(570,83,'E / F-область',18,GRAY)
    s+=line(100,292,100,252,INK)+line(612,292,612,252,INK)
    s+=f'<path d="M100 265 Q355 -25 612 265" fill="none" stroke="{ORANGE}" stroke-width="4"/>'
    s+=arrow(105,276,247,276,TEAL)+text(160,335,'Поверхностная',17,TEAL,anchor='middle')
    s+=rect(285,309,269,39,'#ffe0d4',ORANGE)+text(419,335,'Мёртвая зона',19,ORANGE,anchor='middle')
    s+=text(650,335,'Первый возврат',17,anchor='middle')+text(90,232,'TX',18)+text(615,232,'RX',18)
    save('propagation','Возврат волны и область без уверенного приёма',s,375)

    s=''
    for i,(label,clipped) in enumerate([('Линейный тракт',False),('Ограничение вершин',True)]):
        base=155+i*155
        s+=text(30,base-62,label,19,color=TEAL if not clipped else ORANGE)+line(185,base,750,base,GRAY)
        pts=[]
        for x in range(560):
            val=55*math.cos(math.pi*x/140)*math.cos(2*math.pi*x/9)
            if clipped:val=max(-28,min(28,val))
            pts.append((185+x,base-val))
        s+=curve(pts,TEAL if not clipped else ORANGE,1.4)
    save('two-tone','Двухтональный сигнал на выходе SSB',s,395)
    print(f'Generated {len(list(OUT.glob("*.svg")))} original diagrams')


if __name__ == '__main__':
    main()
