"""Re-use 17Q's exact timing windows for comparing the same game actions."""
from pathlib import Path
from metrics17q import read
import json,sys
if __name__=='__main__':
    data={n:read(n) for n in sys.argv[1:]}
    print(json.dumps(data))
    Path(__file__).with_suffix('.json').write_text(json.dumps(data,indent=2)+'\n','utf8')
