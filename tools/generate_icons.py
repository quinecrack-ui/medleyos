#!/usr/bin/env python3
"""Draws the MedleyOS icon theme (/usr/share/icons/MedleyOS).

Everything comes from this script: there are no third-party images. What the
theme does not have is taken from Breeze (index.theme, "Inherits").

Usage (from the repository root):
    python3 tools/generate_icons.py

Commit the files that it writes, because the image build does not run this
script.

Rules of the style:
- Application icons are an object on a rounded tile (TILE). The light comes
  from above: gradients are lighter at the top, the tile has a light edge, and
  the shadow of the object falls down, in a very dark tone of the tile.
- Folders, files and settings are loose objects. The icons of the panel have a
  single color, which Plasma changes with the color scheme.
- No clipPath, mask or filter: Qt does not apply them, and what they should
  hide would show.
"""

import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ICONS = ROOT / "files/system/usr/share/icons"

# --- Drawing helpers. The canvas is 64x64.


def lg(name, top, bottom, x2=0, y2=1):
    return (f'<linearGradient id="{name}" x1="0" y1="0" x2="{x2}" y2="{y2}"><stop offset="0" stop-color="{top}"/>'
            f'<stop offset="1" stop-color="{bottom}"/></linearGradient>')


def rg(name, inner, outer, cx=.35, cy=.3, r=.8):
    return (f'<radialGradient id="{name}" cx="{cx}" cy="{cy}" r="{r}"><stop offset="0" stop-color="{inner}"/>'
            f'<stop offset="1" stop-color="{outer}"/></radialGradient>')


def R(x, y, w, h, r, fill, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" {extra}/>'


def P(d, fill="none", extra=""):
    return f'<path d="{d}" fill="{fill}" {extra}/>'


def C(x, y, r, fill, extra=""):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" {extra}/>'


def E(x, y, rx, ry, fill, extra=""):
    return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{fill}" {extra}/>'


def G(extra, *parts):
    return f"<g {extra}>" + "".join(parts) + "</g>"


def S(color, width=2, extra=""):
    return f'stroke="{color}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round" {extra}'


# Outline of the tile of an application icon.
TILE = "M32 2 C51 2 62 5 62 32 C62 59 51 62 32 62 C13 62 2 59 2 32 C2 5 13 2 32 2 Z"
EDGE = ("M32 2.8 C50.4 2.8 61.2 5.7 61.2 32 C61.2 58.3 50.4 61.2 32 61.2 "
        "C13.6 61.2 2.8 58.3 2.8 32 C2.8 5.7 13.6 2.8 32 2.8 Z")
SH = 'fill-opacity=".28"'   # shadow of an object: a very dark tone of the tile
I = {}                      # name: (gradients, drawing)


def app(name, top, bottom, defs, *parts):
    """An application: an object on a tile, lit from above.

    "@" in the names of the gradients becomes a prefix of the icon.
    """
    I[name] = (lg("@t", top, bottom) + lg("@h", "#ffffff", '#ffffff" stop-opacity="0') + defs,
               P(TILE, "url(#@t)") + "".join(parts)
               + P(EDGE, "none", 'stroke="url(#@h)" stroke-width="1.6" stroke-opacity=".5"'))


def obj(name, defs, *parts):
    """A loose object, without a tile."""
    I[name] = (defs, "".join(parts))


# --- Applications.
app('browser','#1d3f73','#0d1e3d',rg('@s','#8fe0ff','#1767b8')+lg('@o','#ffd27a','#e08e1f',1,0),
 P('M10.5 44 A25 8.5 -28 0 1 50 14.8','none',S('#a8691a',4)),C(33,34,17.5,'#04102a',SH),C(32,32,17.5,'url(#@s)'),
 P('M29.8 14.6C30.2 14.7 30.6 14.8 31 15C33.2 16.1 32.7 17.8 32.1 19.7C31.6 21.1 31.1 22.7 32 24C33.1 25.6 31.6 26.6 29.8 27.9C28.2 28.9 26.5 30.1 26 32C25.1 35.6 20.2 34.4 14.9 28.3C16.4 21.1 22.4 15.6 29.8 14.6Z','#3fc09c'),
 P('M36 31C40.3 27.6 46 28.6 49.5 31.4C49.5 31.6 49.5 31.8 49.5 32C49.5 38.2 46.3 43.6 41.5 46.7C39.4 46.1 38 43.9 38 41C38 39.4 37.2 38.1 36.4 36.9C35.3 35.1 34.2 33.4 36 31Z','#35ad8d'),
 P('M39.4 16.1C42.9 17.8 45.8 20.6 47.6 24.1C44.1 24.7 40.7 22.3 39.4 16.1Z','#3fc09c'),P('M28.1 49.1C25.1 48.4 22.4 46.9 20.2 44.9C23.7 42.4 27.9 44.5 28.1 49.1Z','#35ad8d'),
 P('M21.5 46C23 46.3 24.5 46.5 26 46.5C37.3 46.5 46.5 37.3 46.5 26C46.5 24.5 46.3 23 46 21.5C48.2 24.4 49.5 28.1 49.5 32C49.5 41.7 41.7 49.5 32 49.5C28.1 49.5 24.4 48.2 21.5 46Z','#062a63','fill-opacity=".35"'),
 E(25,22,6,3.6,'#ffffff','fill-opacity=".45" transform="rotate(-35 25 22)"'),
 P('M10.5 44 C14 52 52 34 54 20 C54.5 16.5 53 15 50 14.8','none',S('url(#@o)',4)),C(53.4,22,4.2,'#fff1cf'))
def folder(a='#46d3c1',b='#128375',bk='#0d6a60'): return (lg('@f',a,b),
 P('M12 20 C12 17.8 13.8 16 16 16 H25 C26.4 16 27.4 16.6 28.2 17.7 L30.4 20.5 H48 C50.2 20.5 52 22.3 52 24.5 V46 H12 Z',bk)+R(17,22.5,30,18,1.8,'#dfe9ea')+R(16,25,32,18,1.8,'#ffffff')+R(20,28.4,17,1.8,.9,'#b9c8cc')+
 P('M9.5 32.6 C9.2 30.6 10.7 29 12.7 29 H51.3 C53.3 29 54.8 30.6 54.5 32.6 L52.4 47 C52.1 49.2 50.4 50.6 48.2 50.6 H15.8 C13.6 50.6 11.9 49.2 11.6 47 Z','url(#@f)')+P('M11 30.4 C11.5 29.9 12 29.7 12.7 29.7 H51.3 C52 29.7 52.6 30 53 30.4','none',S('#c4fff5',1.1)))
fd,fb=folder(); app('files','#f3f7f7','#c3d2d5',fd,P('M10 50.5 H54 L50 54 H14 Z','#39545a',SH),fb)
app('photos','#e8759c','#9d2f5d',lg('@k','#8fd4f2','#fbe3b5'),
 G('transform="rotate(-13 32 32)"',R(12,14,34,36,2.5,'#5d1433',SH),R(11,12.5,34,36,2.5,'#f3dfe6')),
 G('transform="rotate(7 32 32)"',R(18,17,34,36,2.5,'#4a0f28',SH),R(17,15,34,36,2.5,'#ffffff'),R(20,18,28,24,1,'url(#@k)'),C(40.5,24.5,3.6,'#ffb43d'),P('M20 35 L28 26 L35 34 L39 30.5 L48 38 V42 H20 Z','#2b8f86'),P('M20 39 L27 34 L36 42 H20 Z','#176158')))
app('paint','#9a78e0','#4d2f96',lg('@w','#f6d7a4','#c98f4b',1,1)+lg('@m','#ffffff','#9aa7b3',1,0),
 P('M31 14.5 C44 13 54 21 53 32 C52.4 38.4 46 37.5 42.5 39 C38 41 42 46 38 49.5 C33 53.6 12 49 11.5 33.5 C11 23 20 15.6 31 14.5 Z','#25124f',SH+' transform="translate(1 2.5)"'),
 P('M31 13.5 C44 12 54 20 53 31 C52.4 37.4 46 36.5 42.5 38 C38 40 42 45 38 48.5 C33 52.6 12 48 11.5 32.5 C11 22 20 14.6 31 13.5 Z','url(#@w)'),
 C(20.5,28,4,'#e04f45'),C(28.5,21,3.8,'#f2b430'),C(38.5,20.8,3.8,'#22a596'),C(20.6,37.5,3.8,'#3a83cc'),
 G('transform="translate(-3 2.5) rotate(42 40 34)"',R(38,8,4.6,26,2.3,'#c33d3a'),R(38,8,1.7,26,.8,'#f0807a'),R(37.4,32,5.8,6.5,.8,'url(#@m)'),P('M37.4 38.5 H43.2 C44.6 43 42 46 40.3 50 C38.6 46 36 43 37.4 38.5 Z','#2b2140')))
app('office','#57a4ea','#1b4f9c',lg('@p','#ffffff','#e3ebf4'),
 R(16,11,31,43,3,'#08244f',SH),P('M15 12 C15 10.3 16.3 9 18 9 H37 L46 18 V49 C46 50.7 44.7 52 43 52 H18 C16.3 52 15 50.7 15 49 Z','url(#@p)'),P('M37 9 L46 18 H39 C37.9 18 37 17.1 37 16 Z','#a9c3e0'),
 R(20,15,12,3,1.5,'#2f6fbd'),R(20,22,21,2,1,'#b7c5d4'),R(20,26,17,2,1,'#b7c5d4'),R(20.5,38,5,9,1,'#22a596'),R(28,33,5,14,1,'#3a83cc'),R(35.5,35.5,5,11.5,1,'#f0ab2e'))
app('video','#6a3038','#2b1018',lg('@b','#3b4452','#181d26')+lg('@y','#ffcf6b','#e08e1f'),
 R(12,28,42,27,4,'#000000',SH),R(11,26,42,26,4,'url(#@b)'),
 G('transform="rotate(-11 12 25)"',R(11,16.5,42,8.5,2,'#f4f6f8'),*[P(f'M{x} 25 L{x+5} 16.5 H{x+11} L{x+6} 25 Z','#1d232d') for x in(11,23,35)]),
 R(11,26,42,3,0,'#566173'),C(32,40.5,8.6,'url(#@y)'),P('M29.6 36 L37 40.5 L29.6 45 Z','#3a2205','stroke="#3a2205" stroke-width="1.4" stroke-linejoin="round"'))
pad='M20 21 C24 21 25 23.4 28 23.4 H36 C39 23.4 40 21 44 21 C52 21 57 35 56.5 43 C56.2 48 50 49.5 46.6 45 L43 40.4 H21 L17.4 45 C14 49.5 7.8 48 7.5 43 C7 35 12 21 20 21 Z'
def gamepad(): return (lg('@p','#ffffff','#aebac8'), P(pad,'#050a18',SH+' transform="translate(0 3)"')+P(pad,'url(#@p)')+P('M18.2 27 H22 V30.6 H25.6 V34.4 H22 V38 H18.2 V34.4 H14.6 V30.6 H18.2 Z','#2a3345')+C(44,28.2,2.4,'#e5a83b')+C(48.6,32.6,2.4,'#e0564f')+C(39.4,32.6,2.4,'#3b82c4')+C(44,37,2.4,'#1fa89a')+R(29.4,29,5.2,2.4,1.2,'#6d7a8d'))
gd,gb=gamepad(); app('games','#4b5cae','#1e2658',gd,gb)
app('terminal','#58636f','#242b33',lg('@b','#0f161b','#1d2830'),
 R(9,12,46,40,6,'#0a0e12'),R(10.5,13.5,43,37,4.8,'url(#@b)'),P('M10.5 18.3 C10.5 15.6 12.6 13.5 15.3 13.5 H48.7 C51.4 13.5 53.5 15.6 53.5 18.3 V21 H10.5 Z','#33404a'),*[G(f'transform="rotate(45 {x} 17.3)"',R(x-1.5,15.8,3,3,.7,c)) for x,c in((16,'#e6e8eb'),(21.4,'#1fa89a'),(26.8,'#e5a83b'))],
 P('M17 28 L24.5 34 L17 40','none',S('#5ce6cf',3.6)),R(28,39,12,3.4,1.7,'#e6e8eb'))
app('store','#ffd98a','#d98a1c',lg('@b','#ffffff','#dfe6ea'),
 P('M15 24 H49 L52 51 C52.2 53 50.8 54.5 48.8 54.5 H15.2 C13.2 54.5 11.8 53 12 51 Z','#5a3200',SH+' transform="translate(1 2)"'),P('M23 28 V20 C23 9.5 41 9.5 41 20 V28','none',S('#8a5410',3)),P('M15 23 H49 L52 50 C52.2 52 50.8 53.5 48.8 53.5 H15.2 C13.2 53.5 11.8 52 12 50 Z','url(#@b)'),C(23,28,1.7,'#8a5410'),C(41,28,1.7,'#8a5410'),
 G('transform="rotate(45 32 40)"',R(24.6,32.6,6.8,6.8,1.4,'#1fa89a'),R(32.6,32.6,6.8,6.8,1.4,'#3b82c4'),R(24.6,40.6,6.8,6.8,1.4,'#e5a83b'),R(32.6,40.6,6.8,6.8,1.4,'#4a5560')))
app('settings','#f1f4f6','#aab6bf',lg('@k','#ffffff','#c3ccd3')+lg('@b','#39434e','#20272e'),
 R(9,10,46,44,7,'url(#@b)'),*[R(x-1.7,15.5,3.4,33,1.7,'#0f1418')+R(x-1.7,y,3.4,48.5-y,1.7,c)+R(x-6,y-3,12,9.5,2.6,'#000000',SH)+R(x-6,y-4.8,12,9.5,2.6,'url(#@k)')+R(x-3.6,y-.9,7.2,1.8,.9,c) for x,y,c in((18.5,37,'#1fa89a'),(32,23,'#3b82c4'),(45.5,31,'#e5a83b'))])
app('editor','#a6dc6c','#3f8a34',lg('@p','#ffffff','#e6ecdf')+lg('@k','#ffd36b','#e39a21',1,0),
 R(14,13,34,41,3.5,'#143c0f',SH),R(13,11,34,41,3.5,'url(#@p)'),R(13,11,34,7,3,'#2f6f2a'),*[R(x,8,2.6,7,1.3,'#dfe7e9')for x in(18,25,32,39)],
 P('M24 27 L19 32 L24 37 M31 27 L36 32 L31 37','none',S('#2f7fc1',2.8)),R(19,42,14,2.2,1.1,'#b9c6b4'),
 G('transform="translate(-3 1) rotate(38 45 38)"',R(42,17,7,26,1,'url(#@k)'),R(42,15,7,5,2,'#e86f6a'),R(42,19.4,7,2.4,0,'#c8d0d5'),P('M42 43 H49 L45.5 50.5 Z','#f7dcb2'),P('M44.2 47.7 H46.8 L45.5 50.5 Z','#26303a')))
app('archive','#b7c4cd','#5a6b78',lg('@l','#e2b277','#b67c3d')+lg('@r','#b87f42','#8c5a27'),
 P('M32 13 L53 22 V44 L32 55 L11 44 V22 Z','#1c262d',SH+' transform="translate(0 2)"'),P('M11 22 L32 31.5 V54 L11 43.5 Z','url(#@l)'),P('M53 22 L32 31.5 V54 L53 43.5 Z','url(#@r)'),P('M32 12 L53 22 L32 31.5 L11 22 Z','#f0c891'),
 P('M20.5 17.5 L41.5 27.2 V49 L46.5 46.5 V24.9 L25.5 15.1 Z','#1fa89a'),P('M41.5 27.2 L46.5 24.9 V46.5 L41.5 49 Z','#0f7267'),R(39.8,33,8.6,7,1.6,'#e6e8eb','transform="skewY(-26) translate(0 21.5)"'))
app('calculator','#4f9bdc','#17457f',lg('@b','#f7fafc','#c6d1da'),
 R(15,10,36,46,5,'#061d3d',SH),R(14,8,36,46,5,'url(#@b)'),R(18,12,28,11,2.4,'#16323a'),P('M36 15 H42 V20 H36 M30 15 V20','none',S('#7ff0cf',1.8)),
 *[R(18+c*7.4,26.5+r*6.6,5.8,5,1.5,'#f0a52a' if c==3 else '#52616e') for r in range(4) for c in range(4)])
# (position, where the tile starts there)
GRID=((8,9.1),(16,4.3),(24,2.9),(32,2.6),(40,2.9),(48,4.3),(56,9.1))
app('cad','#3b7fd0','#153a75',lg('@s','#ffd98d','#e9a43a',1,1),
 *[P(f'M{x} {a} V{64-a} M{a} {x} H{64-a}','none',S('#8fc0f5',.6,'stroke-opacity=".5"')) for x,a in GRID],P('M12 50 A34 34 0 0 1 46 14','none',S('#d5e9ff',1.6,'stroke-dasharray="3 3.4"')),
 P('M14 17 L52 53 H17 C15.3 53 14 51.7 14 50 Z M22 35.5 V45 H32 Z','#04173a',SH+' fill-rule="evenodd" transform="translate(1.5 2)"'),P('M13 15 L51 51 H16 C14.3 51 13 49.7 13 48 Z M21 34 V43 H30.6 Z','url(#@s)','fill-rule="evenodd"'),*[P(f'M{x} 51 V{48 if i%2 else 46.4}','none',S('#8a5410',1.1)) for i,x in enumerate(range(19,45,4))],
 G('transform="rotate(-38 45 22)"',R(42.4,8,5.2,20,1.4,'#e6564d'),R(42.4,8,1.8,20,.8,'#ff958d'),P('M42.4 28 H47.6 L45 34 Z','#f6e2c2')))
app('music','#f0804f','#93261f',rg('@v','#3d434d','#101318',.4,.35,.75)+lg('@a','#ffffff','#a9b4be'),
 C(30.5,36,21,'#3d0a08',SH),C(29.5,34,21,'url(#@v)'),*[C(29.5,34,r,'none',f'stroke="#5a626e" stroke-width=".7" stroke-opacity=".7"') for r in(18,15.4,12.8)],P('M29.5 34 L15 20 A20 20 0 0 1 21.5 15.6 Z M29.5 34 L44 48 A20 20 0 0 1 37.5 52.4 Z','#ffffff','fill-opacity=".16"'),C(29.5,34,8.6,'#ffc04a'),P('M29.5 25.4 A8.6 8.6 0 0 1 29.5 42.6 Z','#ee9b26'),C(29.5,34,1.9,'#2a1208'),
 P('M52 13 V31 L43 41','none',S('#4a0f0b',3.6,'stroke-opacity=".4" transform="translate(1 1.6)"')),P('M52 13 V31 L43 41','none',S('url(#@a)',3.2)),C(52,13.5,4.8,'#eef2f5'),C(52,13.5,2,'#8894a0'),R(38.4,38.6,8,5,1.4,'#dfe5ea','transform="rotate(-48 42.4 41)"'))
def bub(x,y,w,h,f,l,e=''): 
    t=f'L{x+7} {y+h+6} V{y+h}' if l else f'H{x+w-7} V{y+h+6} L{x+w-15} {y+h}'
    return P(f'M{x+7} {y} H{x+w-7} A7 7 0 0 1 {x+w} {y+7} V{y+h-7} A7 7 0 0 1 {x+w-7} {y+h} '+(f'H{x+15} {t} A7 7 0 0 1 {x} {y+h-7}' if l else f'{t} H{x+7} A7 7 0 0 1 {x} {y+h-7}')+f' V{y+7} A7 7 0 0 1 {x+7} {y} Z',f,e)
app('messages','#54cf98','#136b4a',lg('@w','#ffffff','#d6eee4')+lg('@y','#ffd57a','#eda02a'),
 bub(22,12,31,21,'#063a26',False,SH+' transform="translate(1 2)"'),bub(22,11,31,21,'url(#@y)',False),bub(10,24,33,22,'#063a26',True,SH+' transform="translate(1 2)"'),bub(10,23,33,22,'url(#@w)',True),*[C(x,34,2.5,'#1d8a62') for x in(19,26.5,34)])
app('maps','#7fc5de','#2a6a92',lg('@p','#ff8074','#c92f2b'),
 P('M9 20 L24 14 L40 20 L55 14 V46 L40 52 L24 46 L9 52 Z','#0a2c42',SH+' transform="translate(0 3)"'),P('M9 20 L24 14 V46 L9 52 Z','#d9efc4'),P('M24 14 L40 20 V52 L24 46 Z','#bfe0a4'),P('M40 20 L55 14 V46 L40 52 Z','#d9efc4'),P('M9 34 L24 27 L40 35 L55 27 V33 L40 41 L24 33 L9 40 Z','#74bfe6'),P('M14 46 C20 38 20 24 32 24','none',S('#ffffff',2.6)),P('M14 46 C20 38 20 24 32 24','none',S('#e5a83b',1.6,'stroke-dasharray="3 3"')),
 E(41,42,5,1.8,'#0a2c42','fill-opacity=".35"'),P('M41 42 C35 33 31.5 29 31.5 22.6 A9.5 9.5 0 0 1 50.5 22.6 C50.5 29 47 33 41 42 Z','url(#@p)'),C(41,22.4,3.8,'#ffffff'))
app('notes','#f7f0dc','#cdbf98',lg('@y','#ffe27a','#f3b52c'),
 G('transform="rotate(-6 32 32)"',R(14,15,38,38,2,'#5c4a16',SH),R(13,16,37,37,2,'#dc9a1c'),P('M13 13 H50 V39 L38 51 H15 C13.9 51 13 50.1 13 49 Z','url(#@y)'),P('M50 39 L38 51 V42 C38 40.3 39.3 39 41 39 Z','#d18d14'),R(18.5,24,24,2.4,1.2,'#a56a0c'),R(18.5,30.4,19,2.4,1.2,'#a56a0c'),R(18.5,36.8,13,2.4,1.2,'#a56a0c')),
 E(33.5,18,5,2,'#5c4a16','fill-opacity=".3"'),C(32,14,5,'#d9433c'),C(30.5,12.4,1.6,'#ff9d96'))

# --- Loose objects, without a tile
fd,fb=folder(); obj('folder',fd,G('transform="translate(-6.4 -6.4) scale(1.2)"',fb))
def sheet(a='#ffffff',b='#d3dce3'): return lg('@p',a,b), P('M13 9 C13 6.8 14.8 5 17 5 H38 L51 18 V55 C51 57.2 49.2 59 47 59 H17 C14.8 59 13 57.2 13 55 Z','url(#@p)')+P('M38 5 L51 18 H41 C39.3 18 38 16.7 38 15 Z','#9aa9b6')
sd,sb=sheet(); ln=''.join(R(20,y,w,2.8,1.4,'#93a3b1') for y,w in((25,24),(32,24),(39,18)))
obj('doc',sd,sb,R(20,14,12,4,2,'#3b82c4'),ln,R(20,47,24,5,1.5,'#1fa89a'))
obj('html',sd,sb,P('M27 29 L20 36 L27 43 M37 29 L44 36 L37 43','none',S('#d9682f',4)))
obj('exe',lg('@b','#7cc0f5','#2f73b8')+lg('@k','#ffffff','#dbe5ee'),R(6,12,52,42,6,'url(#@k)'),P('M6 18 C6 14.7 8.7 12 12 12 H52 C55.3 12 58 14.7 58 18 V24 H6 Z','url(#@b)'),*[C(x,18,2,'#ffffff') for x in(40,46,52)],P('M32 28 V41 M25.5 35.5 L32 42 L38.5 35.5','none',S('#2f73b8',4.4)),R(21,46,22,3.6,1.8,'#2f73b8'))
obj('phone',lg('@b','#4a5664','#1d242c')+lg('@s','#ffd27a','#e08e1f',1,1),R(16,3,32,58,7,'url(#@b)'),R(19,8,26,46,2.6,'url(#@s)'),P('M19 40 L45 22 V51.4 C45 52.8 43.8 54 42.4 54 H21.6 C20.2 54 19 52.8 19 51.4 Z','#c9741a','fill-opacity=".55"'),R(28,56.4,8,1.8,.9,'#9aa6b2'))
obj('home',lg('@r','#58dccb','#128375')+lg('@w','#ffffff','#ccd7dd'),P('M14 28 L32 13 L50 28 V53 C50 55 48.7 56 47 56 H17 C15.3 56 14 55 14 53 Z','url(#@w)'),R(26,38,12,18,2,'#e5a83b'),P('M8 32 L32 11 L56 32','none',S('url(#@r)',7)))
obj('down',lg('@a','#7cc0f5','#2f73b8')+lg('@t','#e8eef2','#a9b7c2'),P('M8 40 H18 L22 46 H42 L46 40 H56 V52 C56 55 54 57 51 57 H13 C10 57 8 55 8 52 Z','url(#@t)'),P('M26 6 H38 V24 H48 L32 41 L16 24 H26 Z','url(#@a)'))
obj('photo',lg('@k','#8fd4f2','#fbe3b5'),R(5,10,54,44,5,'#ffffff'),R(9,14,46,36,2,'url(#@k)'),C(42,24,5,'#ffb43d'),P('M9 40 L23 25 L35 38 L41 32 L55 43 V48 C55 49 54 50 53 50 H11 C10 50 9 49 9 48 Z','#2b8f86'))
obj('note',lg('@n','#ff9a6b','#c23b2a'),P('M24 48 V14 L52 8 V42','none',S('url(#@n)',6)),P('M24 14 L52 8 V18 L24 24 Z','url(#@n)'),E(17,49,9,7,'url(#@n)'),E(45,43,9,7,'url(#@n)'))
obj('disk',lg('@d','#eef2f5','#9eabb6'),P('M12 14 C12.6 12 14 11 16 11 H48 C50 11 51.4 12 52 14 L58 36 H6 Z','#c8d2da'),R(5,34,54,20,5,'url(#@d)'),C(48,44,3.4,'#1fa89a'),R(12,42.5,20,3,1.5,'#6d7b88'))
obj('look',lg('@a','#ffe39a','#e5a02b')+lg('@b','#40566e','#16202b'),C(32,32,27,'url(#@a)'),P('M32 5 A27 27 0 0 1 32 59 Z','url(#@b)'),C(32,32,11,'#ffffff'),P('M32 21 A11 11 0 0 1 32 43 Z','#1fa89a'))
obj('update',lg('@a','#5fdcc9','#128375'),C(32,32,27,'url(#@a)'),P('M45 26 A14.5 14.5 0 1 0 46.5 34','none',S('#ffffff',5)),P('M49.5 15.5 V29 H36 Z','#ffffff'))
obj('box',lg('@l','#e2b277','#b67c3d')+lg('@r','#b87f42','#8c5a27'),P('M6 19 L32 30 V60 L6 48 Z','url(#@l)'),P('M58 19 L32 30 V60 L58 48 Z','url(#@r)'),P('M32 6 L58 19 L32 30 L6 19 Z','#f0c891'),P('M17 13.5 L43.5 25.2 V36 L49 33 V22.8 L23 10.5 Z','#1fa89a'))
gd,gb=gamepad(); obj('pad',gd,G('transform="translate(-6.4 -10) scale(1.2)"',gb))
sh='M32 4 L55 12 V30 C55 45 45 55 32 60 C19 55 9 45 9 30 V12 Z'
obj('shield',lg('@a','#5fdcc9','#0f7267'),P(sh,'url(#@a)'),P('M32 4 L55 12 V30 C55 45 45 55 32 60 Z','#073c36','fill-opacity=".25"'),P('M21 31 L29 39 L44 23','none',S('#ffffff',5.6)))
obj('virus',lg('@a','#ff9186','#b92f2f'),P(sh,'url(#@a)'),P('M32 4 L55 12 V30 C55 45 45 55 32 60 Z','#4d0c0c','fill-opacity=".25"'),P('M22 24 L42 40 M42 24 L22 40 M19 32 H45 M32 20 V44','none',S('#ffffff',3)),C(32,32,8,'#ffffff'),C(29.5,30.5,2,'#b92f2f'),C(35,34,1.7,'#b92f2f'))
obj('copy',lg('@a','#9fd0f7','#2f73b8')+lg('@k','#ffffff','#d9e2e9'),R(6,8,38,30,5,'#2a5f97'),R(12,15,38,30,5,'url(#@a)'),C(43,42,16,'#1d3f63'),C(43,42,13.4,'url(#@k)'),P('M43 34 V42.6 L49 46','none',S('#1d3f63',3.4)))
def mon(sc): return R(5,8,54,37,5,'#2a333d')+R(8.5,11.5,47,30,2.4,sc)+P('M26 45 H38 L40 54 H24 Z','#8794a1')+R(18,53,28,4,2,'#c0cad3')
obj('remote',lg('@a','#7cc0f5','#2f73b8')+lg('@s','#ffd27a','#e08e1f'),mon('url(#@a)'),R(39,24,20,35,4.4,'#161c22'),R(41.6,28,14.8,25,1.6,'url(#@s)'))
obj('isolate', lg('@a', '#7cc0f5', '#2468ad'), P(sh, 'url(#@a)'),
    P('M32 4 L55 12 V30 C55 45 45 55 32 60 Z', '#0c2c4d', 'fill-opacity=".25"'),
    *[R(x, y, 11, 11, 2, '#ffffff') for x in (20, 33) for y in (19, 32)])
obj('switches', lg('@a', '#4a5664', '#20272e') + lg('@o', '#5fdcc9', '#148173'), R(5, 6, 54, 52, 9, 'url(#@a)'),
    *[R(13, y, 38, 11, 5.5, color) + C(x, y + 5.5, 7.4, '#ffffff')
      for y, color, x in ((12, 'url(#@o)', 45), (26.5, '#7f8e9a', 19), (41, '#e5a83b', 45))])
obj('screen',lg('@a','#5fdcc9','#2f73b8',1,1),mon('url(#@a)'),P('M8.5 34 L24 20 L37 31 L45 25 L55.5 33 V39 C55.5 40.5 54.5 41.5 53 41.5 H11 C9.5 41.5 8.5 40.5 8.5 39 Z','#123f5c','fill-opacity=".6"'))
obj('net',lg('@a','#7cc0f5','#2f73b8')+rg('@b','#8fd0ff','#2468ad'),C(32,32,27,'url(#@b)'),P('M13 28 A27 27 0 0 1 51 28 M20.5 36.5 A16.5 16.5 0 0 1 43.5 36.5','none',S('#ffffff',5)),C(32,46,4.6,'#ffffff'))
obj('sound',lg('@a','#5a6674','#20272e')+rg('@c','#ffe09a','#d98a1c'),R(12,4,40,56,7,'url(#@a)'),C(32,18,6.4,'#11161b'),C(32,18,3.4,'url(#@c)'),C(32,41,13.6,'#11161b'),C(32,41,10,'url(#@c)'),C(32,41,4,'#7a4a08'))
obj('win',lg('@b','#7cc0f5','#2f73b8')+lg('@k','#ffffff','#d3dee8'),R(5,9,54,46,6,'url(#@k)'),P('M5 15 C5 11.7 7.7 9 11 9 H53 C56.3 9 59 11.7 59 15 V21 H5 Z','url(#@b)'),*[C(x,15,2,'#ffffff') for x in(41,47,53)],R(11,27,17,22,2,'#3b82c4'),R(33,27,20,4,2,'#9fb0be'),R(33,35,20,4,2,'#9fb0be'),R(33,43,13,4,2,'#9fb0be'))
obj('iso',lg('@b','#7cc0f5','#2f73b8')+lg('@k','#ffffff','#d3dee8')+lg('@g','#ffd27a','#d98a1c'),R(5,5,54,54,9,'none',S('url(#@g)',5,'stroke-dasharray="13 8.4"')),R(16,19,32,27,4,'url(#@k)'),P('M16 23 C16 20.8 17.8 19 20 19 H44 C46.2 19 48 20.8 48 23 V27 H16 Z','url(#@b)'),R(21,32,22,3,1.5,'#9fb0be'),R(21,38,14,3,1.5,'#9fb0be'))

obj('clip', lg('@b', '#566173', '#1d232d') + lg('@y', '#ffcf6b', '#e08e1f'), R(4, 12, 56, 42, 6, 'url(#@b)'),
    *[R(x, y, 5, 5, 1.4, '#e6e8eb') for y in (16.5, 44.5) for x in (9, 18.4, 27.8, 37.2, 46.6)],
    R(9, 25, 46, 16, 2, 'url(#@y)'), P('M28 28 L38 33 L28 38 Z', '#3a2205'))
for full in (False, True):
    obj('trash-full' if full else 'trash', lg('@b', '#eef2f5', '#9eabb6'),
        P('M14 20 L22 6 L34 12 L44 5 L51 20 Z', '#ffffff') + P('M34 12 L44 5 L51 20 H36 Z', '#d9e2e9') if full else '',
        P('M11 20 H53 L49 55 C48.7 57.4 47 59 44.6 59 H19.4 C17 59 15.3 57.4 15 55 Z', 'url(#@b)'),
        R(7, 15.5, 50, 7.5, 3.4, '#1fa89a'),
        *[P(d, 'none', S('#7f8e9a', 3)) for d in ('M23 30 L25 51', 'M32 30 V51', 'M41 30 L39 51')])


def folder_with(name, scale=.42):
    """A folder with one of the other drawings on its front."""
    defs, body = I[name]
    offset = 32 - 32 * scale
    I[f'folder-{name}'] = (I['folder'][0] + defs.replace('"@', '"@e'),
                           I['folder'][1] + G(f'transform="translate({offset:.1f} {offset + 9:.1f}) scale({scale})"',
                                              body.replace('#@', '#@e')))


for drawing in ('down', 'doc', 'photo', 'note', 'clip', 'pad'):
    folder_with(drawing)

# --- Icons of the panel. "currentColor" is the text color of the scheme.
T = "currentColor"


def fan(radius):
    """Wi-Fi: a sector with its corner at the bottom."""
    k = radius / 48
    return f"M32 56 L{32 - 30 * k:.1f} {56 - 37.5 * k:.1f} A{radius} {radius} 0 0 1 {32 + 30 * k:.1f} {56 - 37.5 * k:.1f} Z"


LOCK = (P("M47 47 V43 A6 6 0 0 1 59 43 V47", "none", S(T, 4)) + R(43, 47, 20, 15, 3, T))
LIMITED = R(50, 34, 6, 17, 3, T) + C(53, 58, 3.6, T)
SPEAKER = P("M5 23 H17 L33 9 V55 L17 41 H5 Z", T)
WAVES = ("M41 24 A12 12 0 0 1 41 40", "M47.5 15.5 A23 23 0 0 1 47.5 48.5")
BELL = (P("M32 6 C44 6 49 15 49 26 C49 38 53 41 56 46 H8 C11 41 15 38 15 26 C15 15 20 6 32 6 Z", T)
        + P("M24 50 H40 A8 8 0 0 1 24 50 Z", T))


def wifi(strength, extra=""):
    faint = P(fan(48), T, 'fill-opacity=".35"')
    return faint + (P(fan(48 * strength / 100), T) if strength else "") + extra


def volume(waves):
    return SPEAKER + "".join(P(w, "none", S(T, 5)) for w in WAVES[:waves])


PANEL = {
    "audio-volume-high": volume(2), "audio-volume-medium": volume(1), "audio-volume-low": volume(0),
    "audio-volume-muted": SPEAKER + P("M43 24 L59 40 M59 24 L43 40", "none", S(T, 5)),
    "notification-inactive": BELL, "notification-active": BELL + C(51, 13, 9, T),
    "notification-disabled": G('opacity=".45"', BELL) + P("M8 58 L56 8", "none", S(T, 5)),
    "system-lock-screen": (P("M20 30 V20 A12 12 0 0 1 44 20 V30", "none", S(T, 6))
                           + P("M17 28 H47 A6 6 0 0 1 53 34 V52 A6 6 0 0 1 47 58 H17 A6 6 0 0 1 11 52 V34 "
                               "A6 6 0 0 1 17 28 Z M32 36 A4.6 4.6 0 0 0 30 44.7 V50 H34 V44.7 A4.6 4.6 0 0 0 32 36 Z",
                               T, 'fill-rule="evenodd"')),
    "system-suspend": P("M40 6 A27 27 0 1 0 58 40 A22 22 0 0 1 40 6 Z", T),
    "system-reboot": P("M50 20 A22 22 0 1 0 54 34", "none", S(T, 7)) + P("M58 6 V27 H37 Z", T),
    "system-shutdown": P("M19 15 A23 23 0 1 0 45 15 M32 6 V30", "none", S(T, 7)),
}
for level in (0, 20, 40, 60, 80, 100):
    PANEL[f"network-wireless-{level}"] = wifi(level)
    PANEL[f"network-wireless-{level}-locked"] = wifi(level, LOCK)
    PANEL[f"network-wireless-{level}-limited"] = wifi(level, LIMITED)

# --- Names in the theme: folder, drawing and the names that show it.
NAMES = {
    "apps": {
        "browser": "internet-web-browser",
        "files": "system-file-manager org.kde.dolphin",
        "photos": "gwenview org.kde.gwenview",
        "paint": "applications-graphics",
        "office": "applications-office",
        "video": "applications-multimedia",
        "games": "applications-games",
        "terminal": "utilities-terminal org.kde.konsole",
        "store": "plasmadiscover org.kde.discover",
        "settings": "systemsettings preferences-system",
        "editor": "kate kwrite accessories-text-editor org.kde.kate org.kde.kwrite",
        "archive": "ark org.kde.ark",
        "calculator": "accessories-calculator org.kde.kalk org.kde.kcalc",
        "music": "elisa org.kde.elisa",
        "maps": "marble org.kde.marble",
        "notes": "knotes",
    },
    "places": {
        "folder": "folder inode-directory folder-open",
        "home": "user-home",
        "folder-down": "folder-download folder-downloads",
        "folder-doc": "folder-documents",
        "folder-photo": "folder-pictures folder-images",
        "folder-note": "folder-music",
        "folder-clip": "folder-videos",
        "folder-pad": "folder-games",
        "screen": "user-desktop",
        "net": "folder-network network-workgroup folder-remote",
        "trash": "user-trash",
        "trash-full": "user-trash-full",
    },
    "mimetypes": {
        "doc": "text-plain application-vnd.oasis.opendocument.text x-office-document",
        "html": "text-html",
        "exe": ("application-x-ms-dos-executable application-x-msdownload application-x-msi "
                "application-vnd.microsoft.portable-executable"),
        "phone": "application-vnd.android.package-archive",
        "photo": "image-x-generic",
        "note": "audio-x-generic",
        "clip": "video-x-generic",
    },
    "devices": {
        "disk": "drive-harddisk",
    },
    "preferences": {
        "look": "preferences-desktop-theme-global",
        "photo": "preferences-desktop-wallpaper",
        "update": "system-software-update",
        "screen": "preferences-desktop-display video-display",
        "net": "preferences-system-network",
        "sound": "preferences-desktop-sound",
    },
}
# Pages of MedleyOS in System Settings, and two of the Summary page. They go in hicolor, so that they show
# with any icon theme.
PAGES = {"look": "appearance", "paint": "icons", "box": "apps", "win": "windows", "phone": "android", "pad": "games",
         "shield": "anticheat", "virus": "protection", "update": "updates", "photo": "wallpaper",
         "switches": "summary", "remote": "remote", "copy": "copies", "isolate": "isolation"}

INDEX = """[Icon Theme]
Name={name}
Comment=Icons of MedleyOS
Inherits={parent},hicolor
Example=folder
FollowsColorScheme=true
Directories={directories}
"""
FOLDERS = {"apps": "Applications", "places": "Places", "mimetypes": "MimeTypes", "devices": "Devices",
           "preferences": "Applications", "status": "Status"}


def svg(name):
    defs, body = I[name]
    content = (f"<defs>{defs}</defs>" if defs else "") + body
    return document(content.replace("#@", "#").replace('id="@', 'id="'))


def document(content):
    content = re.sub(r" +(/?>)", r"\1", content)
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">{content}</svg>\n'


def panel_svg(content):
    # The class and the id are the ones that KDE looks for to change the color.
    style = ('<style type="text/css" id="current-color-scheme">.ColorScheme-Text { color:#e6e8eb; }</style>')
    return document(f'<defs>{style}</defs><g class="ColorScheme-Text">{content}</g>'
                    .replace('fill="currentColor"', 'class="ColorScheme-Text" fill="currentColor"')
                    .replace('stroke="currentColor"', 'class="ColorScheme-Text" stroke="currentColor"')
                    .replace('class="ColorScheme-Text" fill="none"', 'fill="none"'))


def main():
    for theme, parent in (("MedleyOS", "breeze-dark"), ("MedleyOS-Light", "breeze")):
        folder = ICONS / theme
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir(parents=True)
        folders = FOLDERS if theme == "MedleyOS" else FOLDERS | {"logo": "Applications"}
        index = INDEX.format(name=theme.replace("-", " "), parent=parent, directories=",".join(folders))
        for name, context in folders.items():
            index += f"\n[{name}]\nContext={context}\nSize=48\nMinSize=8\nMaxSize=512\nType=Scalable\n"
        (folder / "index.theme").write_text(index, encoding="utf-8")

    theme = ICONS / "MedleyOS"
    for name in FOLDERS:
        (theme / name).mkdir()
        # The light theme is the same, except for the logo and what it takes from Breeze.
        (ICONS / "MedleyOS-Light" / name).symlink_to(f"../MedleyOS/{name}")
    # The white tile of the logo is not visible on the light panel.
    logo = (ICONS / "hicolor/scalable/apps/medleyos-logo.svg").read_text(encoding="utf-8")
    (ICONS / "MedleyOS-Light/logo").mkdir()
    (ICONS / "MedleyOS-Light/logo/medleyos-logo.svg").write_text(logo.replace("#e6e8eb", "#46535f"),
                                                                 encoding="utf-8")
    for folder, drawings in NAMES.items():
        for drawing, names in drawings.items():
            first, *others = names.split()
            (theme / folder / f"{first}.svg").write_text(svg(drawing), encoding="utf-8")
            for name in others:
                (theme / folder / f"{name}.svg").symlink_to(f"{first}.svg")
    for name, content in PANEL.items():
        (theme / "status" / f"{name}.svg").write_text(panel_svg(content), encoding="utf-8")
        if name.startswith(("audio", "notification", "system")):
            (theme / "status" / f"{name}-symbolic.svg").symlink_to(f"{name}.svg")
    for drawing, page in PAGES.items():
        (ICONS / f"hicolor/scalable/apps/medleyos-{page}.svg").write_text(svg(drawing), encoding="utf-8")
    print("Icons written to", ICONS)


if __name__ == "__main__":
    main()
