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


STYLES = choices("storybook cartoon paper-cut 3d-cartoon low-poly")
VIEWS = choices("establishing wide medium close_up over_shoulder low_angle high_angle two_shot group action")
POSES = choices("look step run carry reach point hug sit hide cheer listen kneel")
EMOTIONS = choices("neutral happy worried afraid surprised sad determined")
PROPS = choices("kite lantern basket seed flower key map apple letter watering_can bell star")
VARIANT = record(dict(scarf=COLOR,coat=COLOR,outfit=TEXT,model=TEXT,sprites={"type":"object","additionalProperties":TEXT}))
CHARACTER = record(dict(name=TEXT,species=choices("fox bear rabbit"),appearance=TEXT,coat=COLOR,scarf=COLOR,
                        outfit=TEXT,scale=number(.75,1.2),build=number(.8,1.2),rig=TEXT,
                        model=TEXT,model_scale=number(.01,100),model_yaw=number(-360,360),
                        sprites={"type":"object","additionalProperties":TEXT},animations=catalog(TEXT),
                        attachments=catalog(choices("head belt")),variants=catalog(VARIANT)),
                   "name species appearance coat scarf outfit scale build rig")
LOCATION = record(dict(name=TEXT,prompt=TEXT,seed={"type":"integer","minimum":0,"maximum":2147483647},
                       ground=choices("deck bank grass stone wood natural"),horizon=number(.3,.62),
                       light=choices("left right"),image=TEXT,foreground=TEXT,views=catalog(TEXT),
                       references=catalog(TEXT),pin_view={"type":"boolean"},anchors=catalog(number(.08,.92)),
                       obstacles=sequence(dict(sequence(number(0,1),4,4),uniqueItems=False))),
                  "name prompt seed ground")
STATE = record(dict(pose=POSES,expression=EMOTIONS,variant=ID,held={"type":"string"},
                    x=number(.08,.92),depth=number(-.4,.7),gaze=choices("left right front"),
                    motion=choices("left right still"),animation=ID,
                    animation_frame={"type":"integer","minimum":0}))
SCENE = record(dict(id=ID,caption=TEXT,location=ID,actors=sequence(ID,1,3),duration=number(.001,86400),
                    start=number(0,1e7),action=choices("look talk face chase give point hug walk sit run hide surprise fear celebrate take carry put kneel"),
                    camera=VIEWS,time=choices("dawn day dusk night"),lighting=choices("warm soft cool night"),
                    weather=TEXT,view=ID,state=catalog(STATE),prop=ID,replaces=ID,water_target=ID,
                    transition={"type":"boolean"}),
               "id caption location actors duration action camera")
SCHEMA = {"$schema":"https://json-schema.org/draft/2020-12/schema",
          **record(dict(version={"type":"integer","enum":[1]},title=TEXT,source=TEXT,style=STYLES,
                        characters=catalog(CHARACTER,1),locations=catalog(LOCATION,1),
                        props=catalog(record(dict(name=TEXT,kind=PROPS,image=TEXT),"name kind")),
                        locks=sequence(TEXT),scenes=sequence(SCENE,1)),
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
    if kind=="object":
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
        if not schema["minItems"]<=len(value)<=schema["maxItems"]:
            raise ValueError(f"{path} cần từ {schema['minItems']} đến {schema['maxItems']} phần tử.")
        if schema["uniqueItems"] and len({json.dumps(i,sort_keys=True) for i in value})!=len(value):
            raise ValueError(f"{path} có phần tử lặp.")
        for i,item in enumerate(value):
            check(item,schema["items"],f"{path}[{i}]")


if __name__=="__main__":
    from pathlib import Path
    Path(__file__).with_name("storyboard.schema.json").write_text(json.dumps(SCHEMA,indent=2)+"\n",encoding="utf-8")
