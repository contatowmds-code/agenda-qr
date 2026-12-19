#!/usr/bin/env python3
"""baixar_texturas.py <pasta>: baixa o conjunto padrão de texturas PBR e céus do Poly Haven (CC0)."""
import sys,os,io,urllib.request
IDS={'cobble':'cobblestone_floor_02','road':'asphalt_02','walk':'concrete_pavement','wall':'plastered_wall_02','wall2':'painted_plaster_wall','basalt':'castle_wall_varriation','roof':'clay_roof_tiles_02','roof2':'grey_roof_tiles','timber':'beam_wall_01','grass':'leafy_grass','rock':'rock_wall_03','brick':'brick_wall_006','soil':'red_laterite_soil_stones'}
d=sys.argv[1] if len(sys.argv)>1 else 'ph';os.makedirs(d,exist_ok=True)
def get(u):
    for _ in range(3):
        try:return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=90).read()
        except Exception as e:err=e
    raise err
for k,n in IDS.items():
    for ch,suf in (('diff','diff'),('nor','nor_gl'),('rough','rough')):
        f=os.path.join(d,f'{k}_{ch}.jpg')
        if not os.path.exists(f):open(f,'wb').write(get(f'https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/{n}/{n}_{suf}_1k.jpg'))
from PIL import Image
for n in ('kloofendal_48d_partly_cloudy_puresky','belfast_sunset_puresky'):
    f=os.path.join(d,f'ceu_{n}.jpg')
    if not os.path.exists(f):Image.open(io.BytesIO(get(f'https://dl.polyhaven.org/file/ph-assets/HDRIs/extra/Tonemapped%20JPG/{n}.jpg'))).convert('RGB').resize((4096,2048)).save(f,quality=88)
print('ok',d)
