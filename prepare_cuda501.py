"""Sao chép các gói đã cài từ nguồn cục bộ tin cậy theo khóa phiên bản."""
from importlib import metadata as m
from pathlib import Path
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.utils import canonicalize_name as key
import sys, shutil, platform
import venv, argparse, subprocess
parser = argparse.ArgumentParser(description='Tạo venv CUDA từ các gói đã cài đúng phiên bản, không dùng mạng.')
parser.add_argument('--extra', type=Path, default=Path('D:/TempsVenv/cit-voice-studio/Lib/site-packages'))
parser.add_argument('--root', type=Path, default=Path('runtime-data/closure501'))
parser.add_argument('--check-only', action='store_true')
args = parser.parse_args()
if sys.version_info[:2] != (3, 13) or sys.platform != 'win32':
    raise SystemExit('Cần Python 3.13 trên Windows')
d = args.root.resolve()
target = d / 'cuda/Lib/site-packages'
alt = {key(x.name): x for x in m.distributions(path=[str(args.extra)]) if key(x.name) in ('transformers', 'huggingface-hub')}
seen = {}

def add(name):
    n = key(name)
    if n in seen:
        return
    x = alt.get(n) or m.distribution(n)
    seen[n] = x
    print(n, x.version, x.metadata.get('Requires-Python'), flush=True)
    if platform.python_version() not in SpecifierSet(x.metadata.get('Requires-Python', '')):
        raise ValueError(n)
    for line in x.requires or []:
        r = Requirement(line)
        if r.marker and (not r.marker.evaluate()):
            continue
        add(r.name)
        if seen[key(r.name)].version not in r.specifier:
            raise ValueError(line)
for name in 'pip torch pillow numpy diffusers transformers accelerate safetensors psutil'.split():
    add(name)
actual = ''.join((f'{n}=={seen[n].version}\n' for n in sorted(seen)))
if actual != Path(__file__).with_name('cuda501.lock').read_text(encoding='utf8'):
    raise SystemExit('Sai phiên bản so với cuda501.lock')
if args.check_only:
    sys.exit(0)
(d / 'cuda').mkdir(parents=True, exist_ok=False)
venv.EnvBuilder(with_pip=False).create(d / 'cuda')
for n, x in seen.items():
    print('copy', n, flush=True)
    for top in sorted({f.parts[0] for f in x.files} - {'..', '__pycache__'}):
        if Path(top).anchor or top in ('.', '..', 'sitecustomize.py', 'usercustomize.py'):
            raise ValueError(top)
        src = Path(x.locate_file(top))
        if src.is_dir():
            shutil.copytree(src, target / top, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'), dirs_exist_ok=True)
        elif src.is_file():
            shutil.copy2(src, target / top)
subprocess.run([d / 'cuda/Scripts/python.exe', '-I', '-m', 'pip', 'check'], check=True)
