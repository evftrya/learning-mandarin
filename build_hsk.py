#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_hsk.py — Melengkapi data/hsk3.json .. hsk6.json dari dataset publik.

Sumber default (array of objects, bukan dict):
  https://raw.githubusercontent.com/clem109/hsk-vocabulary/master/hsk-vocab-json/hsk-level-{n}.json

Format sumber (clem109/hsk-vocabulary):
[
  {"id": 301, "hanzi": "阿姨", "pinyin": "ā yí", "translations": ["maternal aunt", ...]},
  ...
]

Cara pakai:
  python build_hsk.py --level 3 4 5 6
  python build_hsk.py --level 3 --source data/hsk3_source.json
  python build_hsk.py --level 3 --dry-run

Prinsip:
  - TIDAK menimpa entri manual yang sudah ada (dicocokkan berdasarkan hanzi).
  - Entri baru ditambahkan dengan ID baru (hsk{n}_xxx).
  - Arti diterjemahkan ke Bahasa Indonesia via kamus mini; jika tidak ditemukan,
    arti asli bahasa Inggris dipertahankan dengan prefix "EN: ".
"""

import argparse
import json
import os
import re
import sys
import urllib.request
import urllib.error

# ============================================================
# KAMUS EN -> ID MINI
# ============================================================
EN_ID = {
    # Kata kerja umum
    "love":"cinta","like":"suka","hate":"benci","want":"ingin","need":"butuh",
    "eat":"makan","drink":"minum","sleep":"tidur","walk":"berjalan","run":"berlari",
    "see":"melihat","look":"melihat","watch":"menonton","hear":"mendengar","listen":"mendengar",
    "speak":"berbicara","say":"berkata","talk":"berbicara","tell":"memberitahu",
    "read":"membaca","write":"menulis","study":"belajar","learn":"belajar","teach":"mengajar",
    "buy":"membeli","sell":"menjual","give":"memberi","take":"mengambil","bring":"membawa",
    "meet":"bertemu","leave":"pergi","arrive":"tiba","return":"kembali","wait":"menunggu",
    "think":"berpikir","know":"tahu","understand":"mengerti","remember":"ingat","forget":"lupa",
    "begin":"mulai","start":"mulai","end":"selesai","finish":"menyelesaikan",
    "change":"berubah","become":"menjadi","make":"membuat","do":"melakukan",
    "use":"menggunakan","find":"menemukan","lose":"kehilangan","win":"menang","fail":"gagal",
    "hope":"berharap","try":"mencoba","succeed":"berhasil","continue":"melanjutkan",
    "help":"membantu","work":"bekerja","play":"bermain","rest":"istirahat","live":"tinggal",
    "open":"membuka","close":"menutup","push":"mendorong","pull":"menarik",
    "sing":"bernyanyi","dance":"menari","swim":"berenang","jump":"melompat","fly":"terbang",
    "drive":"mengemudi","ride":"mengendarai","sit":"duduk","stand":"berdiri","lie":"berbaring",
    "carry":"membawa","put":"meletakkan","place":"menempatkan","hold":"memegang","catch":"menangkap",
    "throw":"melempar","hit":"memukul","cut":"memotong","break":"memecahkan","fix":"memperbaiki",
    "clean":"membersihkan","wash":"mencuci","cook":"memasak","boil":"merebus","fry":"menggoreng",
    "smile":"tersenyum","laugh":"tertawa","cry":"menangis","shout":"berteriak","whisper":"berbisik",
    "ask":"bertanya","answer":"menjawab","reply":"menjawab","explain":"menjelaskan",
    "agree":"setuju","disagree":"tidak setuju","refuse":"menolak","accept":"menerima",
    "thank":"berterima kasih","apologize":"meminta maaf","forgive":"memaafkan",
    "marry":"menikah","divorce":"bercerai","born":"lahir","die":"mati",
    "grow":"tumbuh","plant":"menanam","water":"menyiram","pick":"memetik",
    "send":"mengirim","receive":"menerima","deliver":"mengantar","post":"mengirim",
    "pay":"membayar","cost":"berharga","spend":"menghabiskan","save":"menyimpan",
    "count":"menghitung","measure":"mengukur","weigh":"menimbang","compare":"membandingkan",
    "choose":"memilih","decide":"memutuskan","plan":"merencanakan","prepare":"bersiap",
    "promise":"berjanji","warn":"memperingatkan","remind":"mengingatkan","suggest":"menyarankan",
    "allow":"mengizinkan","forbid":"melarang","prevent":"mencegah","protect":"melindungi",
    "attack":"menyerang","defend":"membela","fight":"berkelahi","kill":"membunuh",
    "happen":"terjadi","appear":"muncul","disappear":"menghilang","exist":"ada",
    "seem":"tampak","feel":"merasa","touch":"menyentuh","smell":"mencium","taste":"merasakan",
    # Kata benda umum
    "world":"dunia","country":"negara","city":"kota","village":"desa","town":"kota kecil",
    "place_n":"tempat","road":"jalan","street":"jalan","bridge":"jembatan","building":"bangunan",
    "house":"rumah","home":"rumah","room":"kamar","door":"pintu","window":"jendela",
    "wall":"dinding","floor":"lantai","roof":"atap","garden":"taman","yard":"halaman",
    "table":"meja","chair":"kursi","bed":"tempat tidur","sofa":"sofa","desk":"meja tulis",
    "kitchen":"dapur","bathroom":"kamar mandi","toilet":"toilet","garage":"garasi",
    "food":"makanan","rice":"nasi","noodle":"mi","meat":"daging","fish":"ikan",
    "vegetable":"sayur","fruit":"buah","apple":"apel","banana":"pisang","orange":"jeruk",
    "grape":"anggur","watermelon":"semangka","strawberry":"stroberi","peach":"persik",
    "tea":"teh","coffee":"kopi","milk":"susu","egg":"telur","bread":"roti",
    "cake":"kue","cookie":"biskuit","candy":"permen","sugar":"gula","salt":"garam",
    "oil":"minyak","sauce":"saus","soup":"sup","dish":"hidangan","meal":"makanan",
    "school":"sekolah","teacher":"guru","student":"siswa","class":"kelas","lesson":"pelajaran",
    "book":"buku","notebook":"buku catatan","pen":"pulpen","pencil":"pensil","paper":"kertas",
    "family":"keluarga","father":"ayah","mother":"ibu","son":"anak laki-laki","daughter":"anak perempuan",
    "brother":"saudara laki-laki","sister":"saudara perempuan","grandfather":"kakek","grandmother":"nenek",
    "husband":"suami","wife":"istri","friend":"teman","neighbor":"tetangga","stranger":"orang asing",
    "person":"orang","people":"orang-orang","man":"pria","woman":"wanita","child":"anak",
    "boy":"anak laki-laki","girl":"anak perempuan","baby":"bayi","adult":"orang dewasa",
    "doctor":"dokter","nurse":"perawat","police":"polisi","soldier":"tentara","worker":"pekerja",
    "farmer":"petani","artist":"seniman","writer":"penulis","singer":"penyanyi","actor":"aktor",
    "money":"uang","coin":"koin","bill":"tagihan","price":"harga","salary":"gaji",
    "car":"mobil","bus":"bus","train":"kereta","plane":"pesawat","ship":"kapal",
    "boat":"perahu","bicycle":"sepeda","motorcycle":"motor","taxi":"taksi","truck":"truk",
    "time":"waktu","hour":"jam","minute":"menit","second":"detik","day":"hari",
    "week":"minggu","month":"bulan","year":"tahun","morning":"pagi","noon":"siang",
    "afternoon":"sore","evening":"petang","night":"malam","today":"hari ini","tomorrow":"besok",
    "yesterday":"kemarin","now":"sekarang","future":"masa depan","past":"masa lalu",
    "weather":"cuaca","rain":"hujan","snow":"salju","wind":"angin","cloud":"awan",
    "sky":"langit","sun":"matahari","moon":"bulan","star":"bintang","earth":"bumi",
    "mountain":"gunung","river":"sungai","sea":"laut","lake":"danau","ocean":"samudra",
    "forest":"hutan","tree":"pohon","flower":"bunga","grass":"rumput","leaf":"daun",
    "animal":"hewan","dog":"anjing","cat":"kucing","bird":"burung","horse":"kuda",
    "cow":"sapi","pig":"babi","sheep":"domba","chicken":"ayam","duck":"bebek",
    "tiger":"harimau","lion":"singa","elephant":"gajah","monkey":"monyet","rabbit":"kelinci",
    "snake":"ular","turtle":"kura-kura","frog":"katak","insect":"serangga","bee":"lebah",
    "color":"warna","red":"merah","blue":"biru","green":"hijau","yellow":"kuning",
    "black":"hitam","white":"putih","gray":"abu-abu","brown":"cokelat","pink":"merah muda",
    "purple":"ungu","gold":"emas","silver":"perak",
    "language":"bahasa","word":"kata","sentence":"kalimat","question":"pertanyaan","answer_n":"jawaban",
    "problem":"masalah","solution":"solusi","reason":"alasan","result":"hasil","effect":"efek",
    "cause":"penyebab","method":"metode","way":"cara","idea":"ide","plan_n":"rencana",
    "story":"cerita","news":"berita","letter":"surat","message":"pesan","email":"email",
    "game":"permainan","sport":"olahraga","music":"musik","song":"lagu","dance_n":"tarian",
    "movie":"film","picture":"gambar","photo":"foto","art":"seni","painting":"lukisan",
    "dream":"mimpi","hope_n":"harapan","fear_n":"ketakutan","love_n":"cinta","joy":"kebahagiaan",
    "sadness":"kesedihan","anger":"kemarahan","peace":"kedamaian","war":"perang","life":"hidup",
    "death":"kematian","health":"kesehatan","illness":"penyakit","medicine":"obat","hospital":"rumah sakit",
    "body":"tubuh","head":"kepala","face":"wajah","eye":"mata","nose":"hidung",
    "mouth":"mulut","ear":"telinga","tooth":"gigi","hair":"rambut","hand":"tangan",
    "arm":"lengan","leg":"kaki","foot":"kaki","finger":"jari","heart":"jantung",
    "blood":"darah","bone":"tulang","skin":"kulit","brain":"otak","stomach":"perut",
    # Kata sifat
    "good":"baik","bad":"buruk","big":"besar","small":"kecil","tall":"tinggi","short":"pendek",
    "long":"panjang","wide":"lebar","narrow":"sempit","deep":"dalam","shallow":"dangkal",
    "heavy":"berat","light":"ringan","fast":"cepat","slow":"lambat","early":"awal","late":"terlambat",
    "new":"baru","old":"tua","young":"muda","hot":"panas","cold":"dingin",
    "warm":"hangat","cool":"sejuk","dry":"kering","wet":"basah","clean_a":"bersih",
    "dirty":"kotor","hard":"keras","soft":"lembut","strong":"kuat","weak":"lemah",
    "easy":"mudah","difficult":"sulit","simple":"sederhana","complex":"rumit","important":"penting",
    "useful":"berguna","useless":"tidak berguna","true":"benar","false":"salah","real":"nyata",
    "fake":"palsu","happy":"senang","sad":"sedih","angry":"marah","afraid":"takut",
    "brave":"berani","shy":"malu","proud":"bangga","humble":"rendah hati","kind":"baik hati",
    "cruel":"kejam","polite":"sopan","rude":"kasar","quiet":"tenang","noisy":"berisik",
    "busy":"sibuk","free":"bebas","rich":"kaya","poor":"miskin","famous":"terkenal",
    "beautiful":"cantik","ugly":"jelek","handsome":"tampan","pretty":"cantik",
    "smart":"pintar","stupid":"bodoh","clever":"cerdas","wise":"bijak","funny":"lucu",
    "serious":"serius","careful":"hati-hati","careless":"ceroboh","patient":"sabar","impatient":"tidak sabar",
    "healthy":"sehat","sick":"sakit","tired":"lelah","fresh":"segar","hungry":"lapar",
    "thirsty":"haus","full":"kenyang","empty":"kosong","open_a":"terbuka","close_a":"tertutup",
    "same":"sama","different":"berbeda","similar":"mirip","special":"istimewa","common":"umum",
    "possible":"mungkin","impossible":"mustahil","certain":"pasti","sure":"yakin","ready":"siap",
    "safe":"aman","dangerous":"berbahaya","correct":"benar","wrong":"salah","possible_a":"mungkin",
    # Angka
    "zero":"nol","one":"satu","two":"dua","three":"tiga","four":"empat","five":"lima",
    "six":"enam","seven":"tujuh","eight":"delapan","nine":"sembilan","ten":"sepuluh",
    "eleven":"sebelas","twelve":"dua belas","twenty":"dua puluh","hundred":"seratus","thousand":"seribu",
    "million":"sejuta","first":"pertama","second_a":"kedua","third":"ketiga","last":"terakhir",
    # Kata ganti
    "i":"saya","me":"saya","my":"milik saya","you":"kamu","your":"milikmu",
    "he":"dia (lk)","she":"dia (pr)","it":"itu","we":"kami","they":"mereka",
    "this":"ini","that":"itu","these":"ini (jamak)","those":"itu (jamak)",
    "here":"di sini","there":"di sana","where":"di mana","when":"kapan","why":"mengapa",
    "how":"bagaimana","what":"apa","who":"siapa","which":"yang mana","all":"semua",
    "some":"beberapa","many":"banyak","much":"banyak","few":"sedikit","none":"tidak ada",
    "each":"setiap","every":"setiap","both":"keduanya","other":"lain","another":"lainnya",
}

# ============================================================
# POS dari prefix terjemahan
# ============================================================
POS_PREFIXES = [
    ("n.", "nomina"), ("v.", "verba"), ("adj.", "adjektiva"), ("adv.", "adverbia"),
    ("prep.", "preposisi"), ("conj.", "konjungsi"), ("pron.", "pronomina"),
    ("num.", "numeralia"), ("class.", "penggolong"), ("meas.", "penggolong"),
    ("mw.", "penggolong"), ("part.", "partikel"), ("interj.", "interjeksi"),
    ("phr.", "frasa"), ("expr.", "frasa"), ("abbr.", "singkatan"),
]

def strip_pos_prefix(translation):
    t = translation.strip()
    low = t.lower()
    for pref, pos in POS_PREFIXES:
        if low.startswith(pref):
            return pos, t[len(pref):].strip()
    return None, t

def en_to_id(text):
    key = text.lower().strip().strip(".,;:!?'\"()[]")
    if key.startswith("to "):
        key = key[3:].strip()
    if key in EN_ID:
        return EN_ID[key]
    words = re.split(r'[\s/,]+', key)
    found = []
    for w in words:
        w = w.strip(".,;:!?'\"()[]")
        if w in EN_ID:
            found.append(EN_ID[w])
    if found:
        return ", ".join(found)
    return None

def pick_best_meaning(translations):
    if not translations:
        return ("?", "kata", False)
    best = None
    for t in translations:
        pos, cleaned = strip_pos_prefix(t)
        clean_for_lookup = re.sub(r'^to\s+', '', cleaned, flags=re.IGNORECASE).strip()
        id_word = en_to_id(clean_for_lookup)
        if id_word:
            return (id_word, pos or "kata", True)
        if best is None:
            best = (cleaned, pos or "kata")
    if best:
        return (f"EN: {best[0]}", best[1], False)
    return ("?", "kata", False)

# ============================================================
# Normalisasi pinyin
# ============================================================
TONE_MAP = {
    'a': ['ā','á','ǎ','à'], 'e': ['ē','é','ě','è'],
    'i': ['ī','í','ǐ','ì'], 'o': ['ō','ó','ǒ','ò'],
    'u': ['ū','ú','ǔ','ù'], 'v': ['ǖ','ǘ','ǚ','ǜ'],
}

def tone_number_to_accent(syl):
    m = re.match(r'^([a-zA-ZüÜvV]+)([1-5])$', syl)
    if not m:
        return syl
    base, tone = m.group(1).lower(), int(m.group(2))
    if tone == 5:
        return base.replace('v','ü')
    vowel_order = ['a','o','e','i','u','v']
    target_idx = None
    for v in vowel_order:
        if v in base:
            target_idx = base.index(v)
            break
    if target_idx is None:
        return base
    ch = base[target_idx]
    if ch in TONE_MAP:
        accented = TONE_MAP[ch][tone-1]
        return base[:target_idx] + accented + base[target_idx+1:]
    return base

def normalize_pinyin(pinyin):
    if not pinyin:
        return pinyin
    if not re.search(r'[a-zA-ZüÜvV][1-5]\b', pinyin):
        return pinyin.strip()
    syllables = pinyin.strip().split()
    return " ".join(tone_number_to_accent(s) for s in syllables)

# ============================================================
# Fetch sumber
# ============================================================
SOURCES = [
    "https://raw.githubusercontent.com/clem109/hsk-vocabulary/master/hsk-vocab-json/hsk-level-{lvl}.json",
    "https://raw.githubusercontent.com/clem109/hsk-vocabulary/main/hsk-vocab-json/hsk-level-{lvl}.json",
]

def fetch_source(source_url, timeout=20):
    with urllib.request.urlopen(source_url, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))

def load_source_for_level(level, override=None):
    if override:
        if override.startswith(("http://", "https://")):
            print(f"  [src] {override}")
            return fetch_source(override), override
        else:
            print(f"  [src] local: {override}")
            with open(override, "r", encoding="utf-8") as f:
                return json.load(f), override
    last_err = None
    for template in SOURCES:
        url = template.format(lvl=level)
        print(f"  [src] {url}")
        try:
            return fetch_source(url), url
        except urllib.error.HTTPError as e:
            print(f"     -> HTTP {e.code}")
            last_err = e
        except Exception as e:
            print(f"     -> error: {e}")
            last_err = e
    raise RuntimeError(f"Semua sumber gagal untuk level {level}. Error terakhir: {last_err}")

# ============================================================
# PARSE SUMBER -> FORMAT APLIKASI
# Mendukung 2 bentuk:
#   1. List langsung: [ {hanzi, pinyin, translations}, ... ]   <-- clem109
#   2. Dict dengan 'words' atau 'vocabulary': {words: [...]}
# ============================================================
def parse_source(data, level):
    # --- bentuk 1: list langsung ---
    if isinstance(data, list):
        words = data
    # --- bentuk 2: dict dengan 'words' / 'vocabulary' ---
    elif isinstance(data, dict):
        words = data.get("words") or data.get("vocabulary") or []
    else:
        raise RuntimeError(f"Struktur sumber tidak dikenali: {type(data).__name__}")

    if not words:
        raise RuntimeError("Sumber tidak berisi kata (list kosong atau key tidak ditemukan).")

    entries = []
    for i, w in enumerate(words, 1):
        if not isinstance(w, dict):
            continue

        hanzi = (w.get("hanzi") or w.get("word") or w.get("simplified") or "").strip()
        pinyin = (w.get("pinyin") or w.get("romanization") or "").strip()

        # format alternatif jelleverheyen (nested forms)
        if not pinyin and "forms" in w:
            try:
                pinyin = w["forms"][0]["transcriptions"]["pinyin"]
            except Exception:
                pass

        # translations bisa list of str, str, atau list of dict
        trans = w.get("translations") or w.get("meanings") or w.get("english") or []
        if isinstance(trans, str):
            trans = [trans]
        if trans and isinstance(trans[0], dict):
            trans = [t.get("translation", t.get("meaning", "")) for t in trans]
        trans = [str(t) for t in trans if t]

        if not hanzi or not pinyin:
            continue

        pinyin = normalize_pinyin(pinyin)
        meaning_id, pos, translated = pick_best_meaning(trans)

        entries.append({
            "id": f"hsk{level}_{i:03d}",
            "hanzi": hanzi,
            "pinyin": pinyin,
            "meaning_id": meaning_id,
            "part_of_speech": pos,
            "examples": []
        })
    return entries

# ============================================================
# Merge
# ============================================================
def merge(existing, new_entries, level):
    have = {v["hanzi"] for v in existing.get("vocabulary", [])}
    merged = list(existing.get("vocabulary", []))
    added = 0
    for w in new_entries:
        if w["hanzi"] in have:
            continue
        merged.append(w)
        have.add(w["hanzi"])
        added += 1

    for i, v in enumerate(merged, 1):
        v["id"] = f"hsk{level}_{i:03d}"

    existing["vocabulary"] = merged
    note_add = f"build_hsk.py +{added} entri"
    if note_add not in existing.get("note", ""):
        existing["note"] = (existing.get("note", "").rstrip(" .") + " | " + note_add).strip(" |")
    return existing, added

# ============================================================
# Main
# ============================================================
def main():
    ap = argparse.ArgumentParser(description="Lengkapi data HSK 3-6 dari sumber publik.")
    ap.add_argument("--level", nargs="+", type=int, default=[3, 4, 5, 6])
    ap.add_argument("--source", default=None, help="URL atau path lokal dataset (override default)")
    ap.add_argument("--outdir", default="data")
    ap.add_argument("--dry-run", action="store_true", help="Preview tanpa menulis file")
    args = ap.parse_args()

    os.makedirs(args.outdir, exist_ok=True)
    print(f"Folder output: {os.path.abspath(args.outdir)}")

    total_added = 0
    for lvl in args.level:
        path = os.path.join(args.outdir, f"hsk{lvl}.json")
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                existing = json.load(f)
            before = len(existing.get("vocabulary", []))
            print(f"\n[{lvl}] File ada ({before} entri). Menggabungkan...")
        else:
            existing = {"level": lvl, "standard": "HSK 2.0", "note": "", "vocabulary": []}
            before = 0
            print(f"\n[{lvl}] File belum ada. Membuat baru...")

        try:
            data, used = load_source_for_level(lvl, args.source)
        except Exception as e:
            print(f"[{lvl}] GAGAL ambil sumber: {e}", file=sys.stderr)
            continue

        try:
            entries = parse_source(data, lvl)
        except Exception as e:
            print(f"[{lvl}] GAGAL parse: {e}", file=sys.stderr)
            continue

        merged, added = merge(existing, entries, lvl)
        after = len(merged["vocabulary"])
        untranslated = sum(1 for v in merged["vocabulary"] if v["meaning_id"].startswith("EN: "))

        print(f"[{lvl}] Sumber     : {used}")
        print(f"[{lvl}] Entri baru : +{added}  (total {before} -> {after})")
        print(f"[{lvl}] Perlu verifikasi terjemahan (EN:): {untranslated}")

        if args.dry_run:
            print(f"[{lvl}] (dry-run, tidak menulis)")
        else:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(merged, f, ensure_ascii=False, indent=2)
            print(f"[{lvl}] Tersimpan: {path}")
        total_added += added

    print(f"\nSelesai. Total entri baru ditambahkan: {total_added}")
    if total_added and not args.dry_run:
        print("\n⚠  Naikkan versi cache di sw.js (misal hsk-v1 -> hsk-v2) lalu re-deploy.")

if __name__ == "__main__":
    main()