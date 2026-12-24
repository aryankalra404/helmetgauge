"""Do blurred faces in the training photos hurt on clear cameras? The current model on the used-up pictures of rounds 6, 7 and 8, as they are and with the head area blurred. A look, not a pass mark."""
import importlib, json
from PIL import Image, ImageFilter
S=importlib.import_module("81_cover_test"); E=S.earlier(); X=[(Image.open(f).convert("RGB"),b) for _,f,b,_ in E]
def blur(im,b):
    # a soft blur over the head area, roughly like the Bengaluru photos
    x,y,w,h=[int(v) for v in b]; im=im.copy(); B=(x+w//6,y+int(.04*h),x+w-w//6,y+int(.28*h)); q=im.crop(B); im.paste(q.filter(ImageFilter.GaussianBlur(max(1,.02*h))),B[:2]); return im
print("clear  ",json.dumps(S.score_earlier(S.ask("final2",X),E))); print("blurred",json.dumps(S.score_earlier(S.ask("final2",[(blur(i,b),b) for i,b in X]),E)))
