"""Does the tool know when its camera stands still? Practice clips only. A still camera should give a shift near 0; a walking one should not.
Truth: the clip notes (still or moving), and for the size of the shift the same points of the first picture found again later.
usage: 75_camera_still.py PART OF   (splits the clips, so parts can run side by side)"""
import json, sys
import cv2, numpy as np
from PIL import Image
from helmetgauge.track import Camera, moments
class Old:
    """The way before 24 Dec: line up the whole picture at once. The clearest thing in view wins, which at night is the traffic."""
    W = 320
    def __init__(self): self.last, self.at = None, np.zeros(2)
    def __call__(self, im):
        s = im.width / self.W; g = np.float32(im.convert("L").resize((self.W, max(8, round(im.height / s))), Image.BILINEAR))
        if self.last is not None:
            (dx, dy), sure = cv2.phaseCorrelate(self.last, g, cv2.createHanningWindow(g.shape[::-1], cv2.CV_32F))
            if sure > .08 and np.hypot(dx, dy) > .3: self.at = self.at + np.array([dx, dy]) * s
        self.last = g; return tuple(self.at)
if __name__ == "__main__":
    S = [s for s in json.load(open("local/extra/sources.json"))["sources"] if s["split"] == "train" and str(s["file"]).endswith(".mp4") and s.get("camera") in ("still", "moving")]
    for s in S[int(sys.argv[1])::int(sys.argv[2])]:
        A, B, old, new, h = Old(), Camera(), [], [], 0
        for t, im in moments("local/extra/" + s["file"]):
            if t > 10: break
            old.append(A(im)); new.append(B(im)); h = im.height
        r = lambda P: round(100 * float(np.hypot(*np.ptp(np.array(P), axis=0))) / h)
        print(s["camera"], "+".join(s["kind"]), s["id"], "shift in % of the picture height: before", r(old), "now", r(new), flush=True)
