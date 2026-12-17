"""JSON Schema và bộ kiểm tra đúng tập từ khóa sử dụng trong storyboard."""
import json
import math
import re

TEXT = {"type":"string","pattern":r"\S"}
ID = {"type":"string","pattern":"^[a-zA-Z0-9_-]{1,64}$"}
COLOR = {"type":"string","pattern":"^#[0-9a-fA-F]{6}$"}


def choices(values):
    return {"type":"string", "enum":values.split()}


def number(low,high):
    return {"type":"number","minimum":low,"maximum":high}


def record(fields,required=""):
    return {"type":"object","properties":fields,"required":required.split(),"additionalProperties":False}


def catalog(item,minimum=0):
    return {"type":"object","propertyNames":ID,"additionalProperties":item,"minProperties":minimum}


def sequence(item,minimum=0,maximum=999):
    return {"type":"array","items":item,"minItems":minimum,"maxItems":maximum,"uniqueItems":True}


STYLES = choices("storybook cartoon paper-cut 3d-cartoon low-poly storybook-premium cartoon-premium paper-cut-premium")
VIEWS = choices("establishing wide medium close_up over_shoulder low_angle high_angle two_shot group action")
POSES = choices("look step run carry reach point hug sit hide cheer listen kneel talk fear surprise take")
EMOTIONS = choices("neutral happy worried afraid surprised sad determined")
PROPS = choices("kite lantern basket seed flower key map apple letter watering_can bell star")
VARIANT = record(dict(scarf=COLOR,coat=COLOR,outfit=TEXT,model=TEXT,sprites={"type":"object","additionalProperties":TEXT}))
VECTOR = dict(sequence(number(-10000,10000),3,3),uniqueItems=False)
ADAPTER = record(dict(
    bones=catalog(TEXT),
    poses=catalog(record(dict(clip=TEXT,turn=number(0,180),frame={"type":"integer","minimum":0}),"clip")),
    expressions=catalog({"type":"object","additionalProperties":number(-1,1)}),
    attachments=sequence(record(dict(socket=ID,model=TEXT,offset=VECTOR,rotation=VECTOR,
                                     scale=number(.0001,1000)),"socket model"))))
ASSET = record(dict(id=ID,type=choices("animal human fantasy character prop environment"),version=TEXT,
                    source=TEXT,license=TEXT,capabilities=sequence(TEXT,1),metadata={"type":"object"},
                    fingerprint={"type":"string","pattern":"^[a-f0-9]{64}$"}),
               "id type version source license capabilities metadata fingerprint")
CHARACTER = record(dict(name=TEXT,species=ID,adapter=ADAPTER,asset=ASSET,appearance=TEXT,coat=COLOR,scarf=COLOR,
                        outfit=TEXT,scale=number(.75,1.2),build=number(.8,1.2),rig=TEXT,
                        model=TEXT,model_scale=number(.01,100),model_yaw=number(-360,360),
                        sprites={"type":"object","additionalProperties":TEXT},animations=catalog(TEXT),
                        attachments=catalog(ID),variants=catalog(VARIANT)),
                   "name species appearance coat scarf outfit scale build rig")
LOCATION = record(dict(asset=ASSET,name=TEXT,prompt=TEXT,seed={"type":"integer","minimum":0,"maximum":2147483647},
                       ground=choices("deck bank grass stone wood natural"),horizon=number(.3,.62),
                       light=choices("left right"),image=TEXT,foreground=TEXT,views=catalog(TEXT),
                       references=catalog(TEXT),pin_view={"type":"boolean"},anchors=catalog(number(.08,.92)),
                       ground_anchors=catalog(dict(sequence(number(0,1),2,2),uniqueItems=False)),
                       forbidden_zones=sequence(dict(sequence(number(0,1),4,4),uniqueItems=False)),
                       palette=COLOR,backgrounds=catalog(TEXT),
                       obstacles=sequence(dict(sequence(number(0,1),4,4),uniqueItems=False))),
                  "name prompt seed ground")
STATE = record(dict(yaw=number(-360,360),pose=POSES,expression=EMOTIONS,variant=ID,held={"type":"string"},
                    x=number(.08,.92),depth=number(-.4,.7),scale=number(.75,1.2),gaze=choices("left right front"),
                    motion=choices("left right still"),animation=ID,
                    animation_frame={"type":"integer","minimum":0}))
TRANSFORM = record(dict(clip=TEXT,seconds=number(0,3600),turn=number(-180,180),distance=number(-.4,.7),dx=number(-1,1),dy=number(-1,1),scale=number(.25,2),
                        pose=POSES,expression=EMOTIONS,gaze=choices("left right front"),
                        mirror={"type":"boolean"},order={"type":"integer","minimum":-10,"maximum":10}))
PROP_TRANSFORM = record(dict(dx=number(-1,1),dy=number(-1,1),scale=number(.25,2),
                             bone=choices("hand left head"),rotation=number(-180,180),slot=choices("hand head belt"),
                             pin=record(dict(x=number(-2,3),y=number(-2,3),size=number(.001,2)),"x y size")))
LAYOUT = record(dict(orbit=record(dict(yaw=number(-180,180),pitch=number(-65,65)),"yaw pitch"),actors=catalog(TRANSFORM),props=catalog(PROP_TRANSFORM),grass=number(0,1)))
VISUAL = record(dict(version={"type":"integer","enum":[1]},wide=LAYOUT,portrait=LAYOUT),"version")
SCENE = record(dict(id=ID,caption=TEXT,location=ID,actors=sequence(ID,1,3),duration=number(.001,86400),
                    start=number(0,1e7),action=choices("look talk listen face chase give point hug walk sit run hide surprise fear celebrate take carry put kneel"),
                    background_variant=ID,
                    camera=VIEWS,time=choices("dawn day dusk night"),lighting=choices("warm soft cool night"),
                    weather=TEXT,view=ID,state=catalog(STATE),prop=ID,replaces=ID,water_target=ID,
                    visual=VISUAL,transition={"type":"boolean"}),
               "id caption location actors duration action camera")
BIBLE_NOTE = record(dict(aliases=sequence(TEXT), relationship=TEXT, style=STYLES))
DIRECTOR = record(dict(bible=catalog(BIBLE_NOTE), orientation=choices("wide portrait"),
                       target={"type":"integer","minimum":1,"maximum":999}))
SCHEMA = {"$schema":"https://json-schema.org/draft/2020-12/schema",
          **record(dict(version={"type":"integer","enum":[1]},title=TEXT,source=TEXT,style=STYLES,
                        characters=catalog(CHARACTER,1),locations=catalog(LOCATION,1),
                        props=catalog(record(dict(name=TEXT,kind=ID,image=TEXT,asset=ASSET),"name kind")),
                        director=DIRECTOR,warnings=sequence(TEXT),locks=sequence(TEXT),scenes=sequence(SCENE,1)),
                   "version title source style characters locations props scenes")}


def check(value,schema=SCHEMA,path="$"):
    kind = schema["type"]
    valid = {"object":dict,"string":str,"array":list,"integer":int,"number":(int,float),"boolean":bool}
    if (not isinstance(value,valid[kind]) or (kind in ("number","integer") and type(value) is bool)
            or isinstance(value,float) and not math.isfinite(value)):
        raise ValueError(f"{path} cần kiểu {kind}.")
    if "enum" in schema and value not in schema["enum"]:
        raise ValueError(f"{path} cần một trong {schema['enum']}.")
    if "pattern" in schema and not re.search(schema["pattern"],value):
        raise ValueError(f"{path} không đúng mẫu {schema['pattern']}.")
    if kind in ("integer","number") and not schema.get("minimum",-math.inf)<=value<=schema.get("maximum",math.inf):
        raise ValueError(f"{path} nằm ngoài giới hạn cho phép.")
    if kind=="object" and schema!={"type":"object"}:
        missing = set(schema.get("required",[]))-value.keys()
        if missing or len(value)<schema.get("minProperties",0):
            raise ValueError(f"{path} thiếu {', '.join(sorted(missing)) or 'phần tử'}.")
        for key,item in value.items():
            if "propertyNames" in schema:
                check(key,schema["propertyNames"],f"{path}.{key}")
            rule = schema.get("properties",{}).get(key,schema.get("additionalProperties"))
            if not rule:
                raise ValueError(f"{path}.{key} là trường không hỗ trợ.")
            check(item,rule,f"{path}.{key}")
    if kind=="array":
        if path.endswith(".actors") and len(value)>3:
            raise ValueError(f"{path} có {len(value)} nhân vật ({', '.join(value)}). Tối đa 3, hãy chia cảnh.")
        if not schema["minItems"]<=len(value)<=schema["maxItems"]:
            raise ValueError(f"{path} cần từ {schema['minItems']} đến {schema['maxItems']} phần tử.")
        if schema["uniqueItems"] and len({json.dumps(i,sort_keys=True) for i in value})!=len(value):
            raise ValueError(f"{path} có phần tử lặp.")
        for i,item in enumerate(value):
            check(item,schema["items"],f"{path}[{i}]")


if __name__=="__main__":
    from pathlib import Path
    Path(__file__).with_name("storyboard.schema.json").write_text(json.dumps(SCHEMA,indent=2)+"\n",encoding="utf-8")
