#!/usr/bin/env python3
"""audio/kit と audio/inst を、無料で公開されている音源から作り直すスクリプト。

使い方: python3 scripts/build_samples.py 音源を置いたフォルダ
  vd/    https://github.com/sfzinstruments/virtuosity_drums   (CC0)
  vsco/  https://github.com/sgossner/VSCO-2-CE                (CC0)
  GregSullivan.E-Pianos/  https://github.com/sfzinstruments/GregSullivan.E-Pianos (CC BY 3.0)
  karoryfer.emilyguitar/  https://github.com/sfzinstruments/karoryfer.emilyguitar (CC0)
  dg/                     https://github.com/sfzinstruments/Discord-SFZ-GM-Bank (CC0)
  g/                      https://github.com/mrbumpy409/GeneralUser-GS (GeneralUser GS License v2.0)
  karoryfer.growlybass/ https://github.com/sfzinstruments/karoryfer.growlybass (CC0)
  mk/3/, mk/7/           Micro Keys (Meat Beats) の 03 ROADIES と 07 FASTORG を、MIDIノート名の flac に書き出したもの。
                         許可をもらって使っている。音源は本人のPCにあり、公開されていないので別に用意する
  FluidR3_GM.sf2 は Debian の fluid-soundfont-gm               (MIT)
必要なもの: ffmpeg, fluidsynth, numpy, mido
"""
import glob, json, os, re, subprocess, sys, tempfile
import numpy as np
import mido

SRC = os.path.abspath(sys.argv[1])
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "audio")
SF2 = "/usr/share/sounds/sf2/FluidR3_GM.sf2"
SR = 44100


def load(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def save(path, x, rate="96k"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                    "-c:a", "libmp3lame", "-b:a", rate, path], input=x.astype(np.float32).tobytes(), check=True)


def trim(x, th=0.01, pre=0.003):
    peak = np.abs(x).max()
    start = int(np.argmax(np.abs(x) > peak * th))
    return x[max(0, start - int(pre * SR)):]


def fade(x, sec):
    n = min(len(x), int(sec * SR))
    x = x.copy()
    x[-n:] *= np.linspace(1, 0, n) ** 2
    return x


def cut_tail(x, maxlen, floor=0.002):
    peak = np.abs(x).max()
    last = len(x) - int(np.argmax(np.abs(x[::-1]) > peak * floor))
    x = x[:min(last, int(maxlen * SR))]
    return fade(x, min(0.4, len(x) / SR * 0.3))


def norm(x, peak):
    return x * (peak / max(1e-9, np.abs(x).max()))


# ---------------- ドラム ----------------
def pick(pattern, q=0.75):
    """強さの違う録音の中から、強めの方(下から q の位置)を選ぶ"""
    files = sorted(glob.glob(pattern))
    if not files:
        raise SystemExit("見つからない: " + pattern)
    files.sort(key=lambda f: np.abs(load(f)).max())
    return files[int((len(files) - 1) * q)]


def mics(inst, hit, q, mix):
    """同じ打撃を複数のマイクで録ったものを混ぜる。選ぶ強さはオーバーヘッドの音量で決める"""
    base = os.path.basename(pick(f"{SRC}/vd/Samples/oh/{inst}/oh_{hit}*.flac", q))[len("oh_"):]
    parts = []
    for mic, gain in mix:
        p = f"{SRC}/vd/Samples/{mic}/{inst}/{mic}_{base}"
        if os.path.exists(p):
            parts.append(load(p) * gain)
    n = max(map(len, parts))
    return sum(np.pad(p, (0, n - len(p))) for p in parts)


def perc(folder, pattern="*", q=0.75):
    return load(pick(f"{SRC}/vd/Samples/perc/close/{folder}/{pattern}.wav", q))


def gm_drum(note):
    return render([(note, 0)], bank_drum=True, dur=1.5)


def kit():
    close = lambda m: [(m, 1.0), ("oh", 0.7), ("room", 0.25)]
    cym = [("oh", 1.0), ("room", 0.35)]
    d = {  # 名前: (音, 長さの上限, そろえる音量)
        "kick": (mics("kick", "kick_snoff", 0.8, close("kickmic")), 0.9, 0.98),
        "snare": (mics("snare", "snare_center", 0.8, close("snaremic")), 0.9, 0.85),
        "rim": (mics("snare", "snare_crossstick", 0.75, close("snaremic")), 0.5, 0.6),
        "chh": (mics("hh", "hh_closed", 0.7, cym), 0.35, 0.45),
        "ohh": (mics("hh", "hh_open", 0.7, cym), 1.6, 0.45),
        "phh": (mics("hh", "hh_pedal", 0.7, cym), 0.3, 0.35),
        "ride": (mics("ride", "ride_ride", 0.7, cym), 3.0, 0.4),
        "crash": (mics("crash", "crash_crash", 0.8, cym), 3.5, 0.6),
        "tomh": (mics("htom", "htom_center", 0.8, cym), 1.2, 0.8),
        "toml": (mics("ltom", "ltom_center", 0.8, cym), 1.6, 0.85),
        "tamb": (perc("tambourine"), 0.8, 0.45),
        "shk": (perc("shaker", "*Shake1D*"), 0.4, 0.4),
        "cow": (perc("cowbell"), 0.6, 0.55),
        "conh": (perc("conga", "Conga_22_HitN*"), 0.7, 0.65),
        "conl": (perc("tumba"), 0.9, 0.7),
        "clap": (gm_drum(39), 0.7, 0.75),
    }
    # 中タムは、低いタムを3半音高くして作る
    x = d["toml"][0]
    d["tomm"] = (np.interp(np.arange(0, len(x) - 1, 2 ** (3 / 12)), np.arange(len(x)), x).astype(np.float32), 1.4, 0.82)
    for name, (x, maxlen, peak) in d.items():
        save(f"{OUT}/kit/{name}.mp3", norm(cut_tail(trim(x), maxlen), peak), "112k")
        print("kit", name)


# ---------------- 音程のある楽器 ----------------
def render(notes, program=0, bank_drum=False, dur=4.0, vel=96, sf=SF2, chorus="0"):
    mid = mido.MidiFile(ticks_per_beat=500)
    tr = mido.MidiTrack()
    mid.tracks.append(tr)
    tr.append(mido.MetaMessage("set_tempo", tempo=500000))
    ch = 9 if bank_drum else 0
    if not bank_drum:
        tr.append(mido.Message("program_change", program=program, channel=ch))
    tr.append(mido.Message("note_on", note=notes[0][0], velocity=vel, channel=ch))
    tr.append(mido.Message("note_off", note=notes[0][0], velocity=0, channel=ch, time=int(dur * 1000)))
    with tempfile.TemporaryDirectory() as tmp:
        mid.save(f"{tmp}/a.mid")
        subprocess.run(["fluidsynth", "-ni", "-R", "0", "-C", chorus, "-g", "0.6", "-r", str(SR), "-F", f"{tmp}/a.wav", sf, f"{tmp}/a.mid"],
                       check=True, capture_output=True)
        return load(f"{tmp}/a.wav")


NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def named(path):
    m = re.search(r"_([A-G])(#?)(-?\d)(?:_|\.)", os.path.basename(path))
    return 12 * (int(m.group(3)) + 1) + NOTE[m.group(1)] + (1 if m.group(2) else 0)


def tuning(x, midi):
    """鳴っている高さを測って、正しい高さからのずれ(セント)を返す"""
    seg = x[int(0.15 * SR):int(0.15 * SR) + 32768]
    if len(seg) < 4096:
        seg = x[:32768]
    seg = seg - seg.mean()
    ac = np.fft.irfft(np.abs(np.fft.rfft(seg, 1 << 17)) ** 2)
    lag0 = SR / (440 * 2 ** ((midi - 69) / 12))
    lo, hi = int(lag0 * 0.97), int(lag0 * 1.03) + 2
    i = lo + int(np.argmax(ac[lo:hi]))
    a, b, c = ac[i - 1], ac[i], ac[i + 1]
    if not (b >= a and b >= c) or lag0 < 40:  # はっきり測れないときは直さない
        return 0.0
    lag = i + (0.5 * (a - c) / (a - 2 * b + c) if a - 2 * b + c else 0)
    return float(1200 * np.log2(SR / lag / (440 * 2 ** ((midi - 69) / 12))))


def make_loop(x, start=1.2, end=3.2, xf=0.25):
    """伸ばす音:つなぎ目をクロスフェードして、start〜end をくり返せるようにする"""
    n = len(x) / SR
    end = min(end, n - 0.3)
    start = min(start, end * 0.4)
    s, e, f = int(start * SR), int(end * SR), int(min(xf, start * 0.8) * SR)
    y = x[:e].copy()
    t = np.linspace(0, np.pi / 2, f)
    y[e - f:e] = y[e - f:e] * np.cos(t) + x[s - f:s] * np.sin(t)
    y = np.concatenate([y, y[s:s + int(0.3 * SR)]])
    return y, round(s / SR, 4), round(e / SR, 4)


def spaced(files, step):
    """半音 step 以上あけて間引く"""
    out = []
    for m, f in sorted(files):
        if not out or m - out[-1][0] >= step:
            out.append((m, f))
    return out


def onset(x, frac):
    """立ち上がりがゆっくりな録音を、音量が伸びている時の frac 倍になる所から始める(弾いてすぐ鳴るように)"""
    env = np.sqrt(np.convolve(x.astype(np.float64) ** 2, np.ones(441) / 441, "same"))
    level = np.median(env[SR:3 * SR])
    start = max(0, int(np.argmax(env > level * frac)) - int(0.008 * SR))
    y = x[start:].copy()
    n = int(0.008 * SR)
    y[:n] *= np.linspace(0, 1, n)
    return y


def instrument(name, sources, loop, maxlen, tune=True):
    meta = []
    seen = set()
    for midi, x in sources:
        x = trim(x, th=0.02 if loop else 0.01)
        if loop:
            x = onset(x, 0.55)
        if tune:
            cents = tuning(x, midi)
            if abs(cents) > 3:  # ずれている分は、速さを少し変えて直す
                r = 2 ** (-cents / 1200)
                x = np.interp(np.arange(0, len(x) - 1, r), np.arange(len(x)), x).astype(np.float32)
        if midi in seen:
            continue
        seen.add(midi)
        entry = {"m": int(midi)}
        if loop:
            x = norm(x[:int(5 * SR)], 0.8)
            if len(x) < 1.8 * SR:
                continue
            x, a, b = make_loop(x, end=min(maxlen, len(x) / SR - 0.35))
            entry.update(a=a, b=b)
        else:
            x = norm(cut_tail(x, maxlen), 0.85)
        # 大きさをそろえる(伸ばす音はくり返す部分、減る音は鳴り始めの1.5秒の実効値)
        seg = x[int(a * SR):int(b * SR)] if loop else x[:int(1.5 * SR)]
        rms = float(np.sqrt(np.mean(seg ** 2)))
        entry["g"] = round(min(3.0, 0.2 / max(rms, 1e-3)), 3)
        meta.append(entry)
        save(f"{OUT}/inst/{name}/{int(midi)}.mp3", x)
    meta.sort(key=lambda e: e["m"])
    print("inst", name, [e["m"] for e in meta])
    return meta


def files_of(folder, pattern, step):
    # VSCO のファイル名は、中央のド(MIDI 60)を C3 と数えるので、1オクターブ足す
    fs = [(named(f) + 12, f) for f in glob.glob(f"{SRC}/vsco/{folder}/{pattern}")]
    if not fs:
        raise SystemExit("見つからない: " + folder)
    return [(m, load(f)) for m, f in spaced(fs, step)]


def wurli():
    semi = {"c": 0, "db": 1, "d": 2, "eb": 3, "e": 4, "f": 5, "gb": 6, "g": 7, "ab": 8, "a": 9, "bb": 10, "b": 11}
    by = {}
    for f in glob.glob(f"{SRC}/GregSullivan.E-Pianos/Wurlitzer EP200/Samples/*.flac"):
        m = re.match(r"([a-g]b?)(\d)(pp|mp|f|ff)\.", os.path.basename(f))
        if m:
            by.setdefault(12 * (int(m[2]) + 1) + semi[m[1]], {})[m[3]] = f
    return [(n, load(v.get("f") or v.get("mp") or list(v.values())[0])) for n, v in sorted(by.items())]


def growly():
    """指弾き(ピック)のエレキベース。ファイル名の音は、鳴っている高さより1オクターブ上の書き方"""
    flat = {"c": 0, "db": 1, "e": 4, "eb": 3, "gb": 6, "a": 9}
    out = []
    for f in glob.glob(f"{SRC}/karoryfer.growlybass/sustain/*_f_rr1.wav"):
        m = re.match(r"([a-g]b?)(\d)_", os.path.basename(f))
        out.append((12 * (int(m.group(2)) + 1) + flat[m.group(1)] - 12, load(f)))
    return out


def microkeys(program):
    fs = glob.glob(f"{SRC}/mk/{program}/*.flac")
    if not fs:
        raise SystemExit("見つからない: mk/%d" % program)
    return sorted(((int(os.path.basename(f)[:-5]), load(f)) for f in fs), key=lambda s: s[0])


def generaluser(program, notes, dur):
    return [(m, render([(m, 0)], program=program, dur=dur, sf=f"{SRC}/g/GeneralUser-GS.sf2")) for m in notes]


def emily(layer):
    pc = {"c": 0, "db": 1, "d": 2, "eb": 3, "e": 4, "f": 5, "gb": 6, "g": 7, "ab": 8, "a": 9, "bb": 10, "b": 11}
    out = []
    for f in glob.glob(f"{SRC}/karoryfer.emilyguitar/notes/*_{layer}_rr1.wav"):
        m = re.match(r"([a-g]b?)(\d)_", os.path.basename(f))
        out.append((12 * (int(m.group(2)) + 1) + pc[m.group(1)], load(f)))
    if not out:
        raise SystemExit("見つからない: karoryfer.emilyguitar")
    return sorted(out, key=lambda s: s[0])


def acoustic():
    fs = glob.glob(f"{SRC}/dg/Discord GM/Melodic/026-Acoustic Guitar (steel)/*.wav")
    if not fs:
        raise SystemExit("見つからない: dg (Discord-SFZ-GM-Bank)")
    return sorted(((int(re.search(r"GM2_(\d+)", f).group(1)), load(f)) for f in fs), key=lambda s: s[0])


def main():
    kit()
    gm = lambda prog, notes, dur: [(m, render([(m, 0)], program=prog, dur=dur)) for m in notes]
    meta = {
        "epiano": instrument("epiano", microkeys(3), False, 5.0, tune=False),
        "wurli": instrument("wurli", wurli(), False, 4.0, tune=False),
        "organ": instrument("organ", microkeys(7), True, 3.4, tune=False),
        "clav": instrument("clav", gm(7, range(36, 97, 6), 2.5), False, 2.0, tune=False),
        "flute": instrument("flute", files_of("Woodwinds/Flute/susvib", "*_v1_1.wav", 3), True, 3.4),
        "clarinet": instrument("clarinet", files_of("Woodwinds/Clarinet/susLong", "*_v2_rr1_sum.wav", 3), True, 3.4),
        "oboe": instrument("oboe", generaluser(68, range(58, 90, 3), 5.0), True, 3.4, tune=False),
        "bassoon": instrument("bassoon", generaluser(70, range(34, 74, 3), 5.0), True, 3.4, tune=False),
        "strings": instrument("strings",
                              [s for s in files_of("Strings/Cello Section/susvib", "*_v1_1.wav", 4) if s[0] < 55]
                              + [s for s in files_of("Strings/Violin Section/susVib", "*_v1.wav", 4) if s[0] >= 55],
                              True, 3.4),
        "ebass": instrument("ebass", growly(), False, 3.5),
        # スラップ:低い音は親指で叩く音、高い音は指ではじく音(プル)
        "slap": instrument("slap", [(m, render([(m, 0)], program=36 if m < 48 else 37, dur=2.5, vel=112, sf=f"{SRC}/g/GeneralUser-GS.sf2")) for m in range(28, 68, 3)], False, 2.2, tune=False),
        "agtr": instrument("agtr", acoustic(), False, 3.5),
        "egtr": instrument("egtr", emily("mf"), False, 3.5),
        "dgtr": instrument("dgtr", emily("f"), False, 3.5),
        "marimba": instrument("marimba", files_of("Percussion/Marimba", "*_loud_01.wav", 1), False, 2.5),
    }
    with open(f"{OUT}/inst/map.json", "w") as f:
        json.dump(meta, f, separators=(",", ":"))


main()
