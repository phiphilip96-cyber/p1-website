import sys
from rembg import remove, new_session
from PIL import Image
quelle, ziel, modell = sys.argv[1], sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else 'u2net_human_seg')
s = new_session(modell)
im = Image.open(quelle).convert('RGB')
aus = remove(im, session=s, post_process_mask=True)
aus.save(ziel)
print(ziel, aus.size, aus.mode)
