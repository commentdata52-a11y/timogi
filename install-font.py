"""Install your licensed IRANSans TTF locally before build."""
from pathlib import Path
import shutil,sys
if len(sys.argv)!=2:raise SystemExit('Usage: python install-font.py /path/to/IRANSans.ttf')
source=Path(sys.argv[1]).expanduser().resolve()
if not source.is_file() or source.suffix.lower()!='.ttf':raise SystemExit('A licensed IRANSans TTF file is required.')
with source.open('rb') as f:
    if f.read(4) not in (b'\x00\x01\x00\x00', b'true'):raise SystemExit('Invalid TrueType font.')
dest=Path(__file__).resolve().parent/'frontend/public/fonts/iransans.ttf'
dest.parent.mkdir(parents=True,exist_ok=True)
if source!=dest:shutil.copyfile(source,dest)
print('Font installed locally:',dest)
