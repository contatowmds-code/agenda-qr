#!/usr/bin/env python3
"""baixar_modelos.py <pasta>: baixa modelos 3D reais (glTF 1k, CC0) do Poly Haven + pessoas animadas (three.js examples). Roda uma vez por sessão."""
import sys,os,json,urllib.request
IDS=['street_lamp_01','street_lamp_02','modular_street_seating','painted_wooden_bench','outdoor_table_chair_set_01','wooden_barrels_01','wine_barrel_01','modular_electricity_poles','fire_hydrant','concrete_road_barrier','jacaranda_tree','island_tree_01','island_tree_02','island_tree_03','pine_tree_01','fir_tree_01','shrub_01','shrub_sorrel_01','grass_medium_01','grass_medium_02','potted_plant_01','planter_box_01','wicker_basket_01','ship_pinnace','flood_lights','WoodenTable_01','wooden_crate_01','hand_truck','Lantern_01','metal_trash_can']
PEOPLE={}  # personagens Mixamo removidos do pacote (licença): os bonecos 2D do toon2d.js os substituem
d=sys.argv[1] if len(sys.argv)>1 else 'models';os.makedirs(d,exist_ok=True)
def get(u):
    for _ in range(3):
        try:return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=120).read()
        except Exception as e:err=e
    raise err
ok=[]
for i in IDS:
    try:
        f=json.loads(get(f'https://api.polyhaven.com/files/{i}'))['gltf']['1k']['gltf']
        o=os.path.join(d,i);os.makedirs(o,exist_ok=True)
        p=os.path.join(o,f['url'].split('/')[-1])
        if not os.path.exists(p):open(p,'wb').write(get(f['url']))
        for rel,v in f.get('include',{}).items():
            q=os.path.join(o,rel);os.makedirs(os.path.dirname(q),exist_ok=True)
            if not os.path.exists(q):open(q,'wb').write(get(v['url']))
        ok.append(i)
    except Exception as e:print('falhou',i,e)
for k,fn in PEOPLE.items():
    p=os.path.join(d,fn)
    try:
        if not os.path.exists(p):open(p,'wb').write(get('https://raw.githubusercontent.com/mrdoob/three.js/dev/examples/models/gltf/'+fn))
        ok.append(k)
    except Exception as e:print('falhou',k,e)
json.dump(ok,open(os.path.join(d,'index.json'),'w'))
print('ok',len(ok),d)
