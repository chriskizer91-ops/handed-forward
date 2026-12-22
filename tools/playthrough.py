# Plays the whole story, start to finish, and prints every line, book page and choice. About a minute.
#   python3 tools/playthrough.py 0          always take the first choice (0, 1 or 2)
#   python3 tools/playthrough.py 1 looks    also stop at the small things to notice
# Pictures of the main moments go to /tmp/shots. Add HANDED="some text" to start with a page inside the front cover.
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import Rig
pick = int(sys.argv[1]) if len(sys.argv) > 1 else 0; looks = 'looks' in sys.argv
SHOTS = {"Oh. You're up": 'arrive', "What am I?": 'whatami', "First bridge I ever": 'bridge', "You know my name": 'name', "Look at the water.": 'sunset', "crab in my boot": 'crab', "enough for two.": 'two', "My brother died": 'brother',
         "strange way to be known": 'strange', "whole island": 'tower', "It'll come to me": 'lost', "Look at that! Wick": 'light', "looked at me like I was new. Do": 'new', "The path is empty": 'empty', "very big, and very": 'dock', "Somebody has to": 'lit',
         "You must be Wick": 'june', "Eli was my dad": 'dad', "kept in my coat": 'coat', "last night it came on": 'cameon', "Together, you don't": 'together', "I'm June. That's all right": 'again', "Spring comes back": 'spring'}
st = {'hf-page': json.dumps([os.environ['HANDED']])} if os.environ.get('HANDED') else {}
t = time.time()
with Rig(quiet=False, port=8791 + pick, storage=st) as r:
    r.js('__HF.audioStart = () => {}'); r.begin(); r.play(pick=pick, looks=looks, shots=SHOTS)
    done = r.js('!!__HF.G.ending'); print('FINISHED' if done else 'DID NOT FINISH', round(time.time() - t), 's', 'errors:', r.errs[:5]); sys.exit(0 if done and not r.errs else 1)
