"""Fetch original conference archive without overwriting existing input."""
import gzip
import shutil
import urllib.request
from pathlib import Path
URL='https://icpmconference.org/2019/wp-content/uploads/sites/6/2019/01/log_IEEE.xes_.gz'
DEST=Path('data/raw/log_IEEE.xes.gz')
if __name__=='__main__':
    DEST.parent.mkdir(parents=True,exist_ok=True)
    if DEST.exists():
        print(f'Using existing {DEST}; audit will hash it.')
    else:
        temp=DEST.with_suffix('.part')
        try:
            with urllib.request.urlopen(URL,timeout=90) as response, temp.open('xb') as out:
                shutil.copyfileobj(response,out)
            with gzip.open(temp,'rb') as f:
                if not f.read(2): raise ValueError('Empty archive')
            temp.rename(DEST)
        except Exception:
            temp.unlink(missing_ok=True)
            raise
