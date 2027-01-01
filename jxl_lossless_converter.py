#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
無劣化JXL一括変換 (jxl-lossless-converter v1.0.1)
  変換はすべて無劣化のみ:
  非可逆WebPはスキップし、不可逆圧縮は一切かけない。

指定フォルダ配下の画像を走査し、JPEG XLへ変換する。
  - PNG            -> 可逆JXL (cjxl -d 0。パレット形式は既定でスキップ。
                      「パレット展開」オプションONでRGB/RGBAへ展開して変換)
  - WebP (可逆のみ) -> 可逆JXL (dwebpで展開してから cjxl -d 0、ICC/EXIF/XMP引き継ぎ)
  - JPEG           -> 無劣化トランスコード (cjxl --lossless_jpeg=1、元のJPEGを完全復元可能)
  - BMP (16/24/32bit) / TGA (トゥルーカラー・グレースケール) /
    PNM (PBM/PGM/PPM/PAM) / QOI
                   -> 自前デコーダで展開し中間PNG経由で可逆JXL (cjxl -d 0)
  パレット形式 (PNGカラータイプ3、1/4/8bit BMP、カラーマップTGA) は、
  色一覧表と番号をJXLに残せないため既定でスキップする。オプション
  「パレット形式を展開して変換する」(GUIチェックボックス / CLI
  --expand-palette、config.jsonに保存) をONにすると、パレットを
  RGB (tRNS/アルファありはRGBA) へ展開してから可逆JXL化する。
  ピクセル色は完全一致で検証するが、パレット番号・色一覧表自体は
  保持されない (ログに明示)。展開結果が全て無彩色ならグレースケール
  JXLとして変換する。RLE圧縮パレットBMPは展開ONでも未対応でスキップ
  (カラーマップTGAのRLEは対応)。GIF/TIFFは対象外。
  グレースケールはグレースケールのまま変換し、JXL側もグレースケール
  (チャンネル数一致) であることを検証する。RGB化していたら原本を残す。

手動グレースケール化 (GUI「グレースケール化」ボタン / CLI --grayscale):
  対象として登録したファイル/フォルダに対し、ボタンで処理を選ぶ。
  「変換開始」は通常のJXL一括変換、「グレースケール化」は登録済み対象を
  同じ形式・同じファイル名のままその場でグレースケール化する
  (フォルダ整理用。JXL化はしない)。自動判定はしない。
  - JPEG: jpegtran -grayscale -optimize -copy all で色成分だけを
    捨てる (輝度は無劣化、EXIF/XMP/コメント保持、寸法一致を検証。
    RGB等のカラーICCは破棄してログに明示。カラーには戻せない)。
  - PNG: グレースケールPNGへ置き換え (テキスト・EXIF・解像度 pHYs は
    保持して検証。RGB ICC/sRGB/cHRM等の色メタデータは破棄してログに
    明示。破損したメタデータがある場合は置き換えない)。
  - BMP: 24bit無彩色BMP / TGA: グレースケールTGA /
    PNM: PGM (PAMはグレースケールPAM) / QOI: 無彩色QOI へ置き換え。
    輝度 (BT.601) 変換でピクセル値が変わり、元には戻せない。
  - WebP: グレースケールPNG経由で cwebp -lossless により
    無彩色WebPへ置き換え (輝度変換、元には戻せない)。
  - JXL: グレースケールJXLへ置き換え。JPEG復元データ (jbrd) 入りは
    元JPEG復元 -> jpegtran -> 無劣化トランスコード (輝度無劣化)、
    ピクセルJXLはPNG展開 -> 輝度変換 -> 可逆JXL。Exif/exif・xml (XMP)・
    テキスト原文uuidボックスはバイト列のまま新JXLへ引き継いで存在を検証し、
    カラーICC (iccpボックス/コーデストリーム内) は破棄してログに明示する。
  - グレースケール化のメタデータ方針: 意味が残るもの (EXIF/XMP/テキスト/
    解像度等) は引き継ぎ、色だけのもの (RGB ICC等) は破棄してログに明示。
    判別できない未知メタデータ (未知ボックス/uuid、判別不能なbrob/jumb・
    ICC、未知PNGチャンク等) がある場合は既定で置き換えを中止して原本を
    保持する。オプション「未知メタデータを破棄して進める」(GUIチェック
    ボックス / CLI --discard-unknown-metadata、config.jsonに保存、既定OFF)
    をONにすると、未知メタデータを破棄した旨をログに明示して進める。
  - 既にグレースケールのものはスキップする。パレット展開ONのときは
    パレット形式も展開してグレースケール化する (PNGパレット->
    グレースケールPNG、BMPパレット->無彩色BMP、カラーマップTGA->
    グレースケールTGA)。OFFのときはパレット形式をスキップする。

安全策:
  - 変換後に必ず検証する。PNG/WebPはピクセル一致に加え、ICC/EXIF/XMP・
    PNGの iCCP/sRGB/gAMA/cHRM/eXIf/pHYs・WebPのICC/EXIF/XMP がJXL側
    (iccp/exif/xmlボックス、またはdjxl出力PNGのチャンク) に引き継がれたか
    確認する。JPEGは元のJPEGへのビット単位の復元 (SHA-256一致) を確認する。
  - ピクセル検証に合格したJXLは配置するが、メタデータ引き継ぎやテキスト
    原文 (uuidボックス) の読み戻しを確認できない場合は元ファイルを削除せず
    残し、その旨を表示する。検証に合格したファイルだけ元ファイルを削除する
    (設定で変更可)。削除直前にはキャンセル有無と元ファイルの
    (サイズ, 更新時刻) が走査時から変わっていないことも再確認する。
  - 同名の .jxl が既にある場合、出力名が衝突する場合はスキップする。
  - アニメーションPNG/WebP、非可逆WebP、RLE圧縮BMPはスキップする。
    パレット形式は展開オプションOFF (既定) のときスキップする。
  - PNGのテキストメタデータ (tEXt/zTXt/iTXt) はJXLへ移植する:
    XMP (xmlボックス) にキー=値で格納し、原文チャンクもuuidボックスに
    保存する (--extract-text で読み出し、--restore-png でPNGへ復元)。
  - JXLが元ファイルより大きくなる場合は既定で変換しない。

依存: Python 3.10+ 標準ライブラリのみ (tkinter含む)。
外部ツール: cjxl.exe / djxl.exe (必須)、dwebp.exe / webpmux.exe (WebP変換時)、
cwebp.exe (WebPグレースケール化時)、
jpegtran.exe (グレースケール化でJPEG/JPEG由来JXLを扱う時)、
7z.exe (7zアーカイブを扱う時。zipは標準ライブラリで処理)。
「外部ツールを更新」は libjxl (jxlinfo含む) / libwebp (cwebp/webpinfo含む)
に加え、IJG公式 jpegtran (単体exe、winget-pkgsマニフェストのSHA-256で
検証) と、7-Zip公式 7za.exe (単体exe、GitHub公式リリースのSHA-256で
検証し tools/7z.exe として配置) も tools/ へ配置する。
CLI: 変換オプション (--effort/--grayscale/--yes等) には --cli が必須で、
付け忘れはエラーになる (フォルダだけの指定はGUIへの登録として開く)。
--extract-text / --restore-png / --update-tools は単独指定専用。
CLIの終了コードは成功0、変換失敗・見つからない対象1、指定誤り2、中断130。

"""

import argparse
import hashlib
import json
import os
import queue
import re
import secrets
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import time
import zlib
from dataclasses import dataclass, field
from pathlib import Path

VERSION = "1.1.0"
# PyInstaller製exe (frozen) では __file__ が一時展開フォルダを指すため、
# config.json / tools / ログの置き場所はexe自体のあるフォルダにする
if getattr(sys, "frozen", False):
    SCRIPT_DIR = Path(sys.executable).resolve().parent
else:
    SCRIPT_DIR = Path(__file__).resolve().parent
CONFIG_PATH = SCRIPT_DIR / "config.json"

TARGET_EXTS = {".png", ".webp", ".jpg", ".jpeg",
               ".bmp", ".tga", ".ppm", ".pgm", ".pam", ".pbm", ".pnm",
               ".qoi"}
_EXT_KIND = {".png": "png", ".webp": "webp", ".jpg": "jpeg",
             ".jpeg": "jpeg", ".bmp": "bmp", ".tga": "tga",
             ".ppm": "pnm", ".pgm": "pnm", ".pam": "pnm",
             ".pbm": "pnm", ".pnm": "pnm", ".qoi": "qoi"}

# ツールの自動検出候補 (既知のインストール先)
TOOL_CANDIDATES = {
    "cjxl": [],
    "djxl": [],
    "dwebp": [],
    "webpmux": [],
    "jpegtran": [],
    "cwebp": [],
    # 更新機能が tools/ へ配置する補助ツール (既知配置の候補はないが
    # load_config / 更新結果 / 健全性チェックの対象に含める)
    "jxlinfo": [],
    "webpinfo": [],
    # 7zアーカイブの展開・再圧縮に使う (インストール済み7-Zipを検出)
    "7z": [r"C:\Program Files\7-Zip\7z.exe",
           r"C:\Program Files (x86)\7-Zip\7z.exe",
           ],
    # RAR再圧縮用 (ユーザーが所有するWinRARのrar.exe。同梱はしない)
    "rar": [r"C:\Program Files\WinRAR\rar.exe",
            r"C:\Program Files (x86)\WinRAR\rar.exe",
            ],
}

# 外部ツール更新が tools/ へ配置する全exe (返り値・健全性チェック対象)
_UPDATER_TOOLS = ("cjxl", "djxl", "jxlinfo", "dwebp", "webpmux",
                  "cwebp", "webpinfo", "jpegtran", "7z")


def _safe_print(*args, sep=" ", end="\n", file=None, flush=False):
    """cp932コンソール等で表せない文字 (絵文字を含むファイル名等) が
    あっても UnicodeEncodeError で落ちない print。
    表せない文字は置換文字にして出す (ログファイル側はUTF-8で原文保持)。"""
    text = sep.join(str(a) for a in args)
    try:
        print(text, end=end, file=file, flush=flush)
    except UnicodeEncodeError:
        stream = file if file is not None else sys.stdout
        encoding = getattr(stream, "encoding", None) or "utf-8"
        buffer = getattr(stream, "buffer", None)
        if buffer is not None:
            buffer.write(text.encode(encoding, "replace")
                         + end.encode(encoding, "replace"))
            buffer.flush()
        else:
            print(text.encode(encoding, "replace").decode(encoding),
                  end=end, file=file)


# メタデータ系 zlib 展開 (iCCP / zTXt / iTXt / テキスト原文uuid) の上限。
# 正当なプロファイル・テキストはこれより十分小さい。超えたら破損として
# 扱い、原本保持側へ倒す (zip爆弾でメモリを食い潰さない)。
_MAX_METADATA_DECOMPRESSED = 64 << 20


def _zlib_decompress_capped(data, max_size: int, wbits=zlib.MAX_WBITS):
    """展開結果が max_size を超えたら ValueError にする zlib 展開。
    末尾の余分なデータは従来どおり無視するが、途中で切れた
    ストリームはエラーにする。"""
    decomp = zlib.decompressobj(wbits)
    try:
        out = decomp.decompress(data, max_size + 1)
        if len(out) > max_size or decomp.unconsumed_tail:
            raise ValueError(
                f"zlib展開結果が上限 {max_size:,} bytes を超えています")
        out += decomp.flush(max_size + 1 - len(out))
    except zlib.error as e:
        raise ValueError(f"zlib展開失敗: {e}") from e
    if len(out) > max_size:
        raise ValueError(
            f"zlib展開結果が上限 {max_size:,} bytes を超えています")
    if not decomp.eof:
        raise ValueError("zlibストリームが途中で終わっています")
    return out


def _replace_with_retry(src, dest, attempts=6, delay=1.0):
    """os.replace。同期ソフト/ウイルススキャンの一時ロック
    (PermissionError) に備えて数回リトライする。"""
    for attempt in range(attempts):
        try:
            os.replace(src, dest)
            return
        except PermissionError:
            if attempt == attempts - 1:
                raise
            time.sleep(delay)


def _temp_sibling_path(path, tag: str) -> Path:
    """path と同じフォルダに置く一時ファイルのパス。
    元の名前が長くても、名前全体が長くなりすぎないよう幹を切り詰める
    (コンポーネント長255・MAX_PATH対策)。tag は ".part" 等の目印で、
    そのまま名前に含める。既存ファイルとは衝突させない。"""
    path = Path(path)
    suffix = (f".{tag}{os.getpid():x}-{time.time_ns():x}-"
              f"{secrets.token_hex(3)}")
    # 親パスが長い場合は名前側を短くして全体を収める
    budget = min(200, max(64, 250 - len(str(path.parent)) - 1))
    stem = path.stem
    ext = path.suffix
    keep = max(1, budget - len(suffix) - len(ext))
    candidate = path.with_name(stem[:keep] + ext + suffix)
    counter = 0
    while candidate.exists():
        counter += 1
        candidate = path.with_name(
            stem[:keep] + ext + suffix + f"-{counter}")
    return candidate


def _is_usable_file(path) -> bool:
    """存在し、0バイトでないファイルか (破損した空exe等を掴まないため)。"""
    try:
        p = Path(path)
        return p.is_file() and p.stat().st_size > 0
    except (OSError, TypeError, ValueError):
        return False


def _exe_healthy(path) -> bool:
    """exeとしての最低限の健全性: サイズ>0 かつ MZ ヘッダを持つ。"""
    try:
        p = Path(path)
        if not p.is_file() or p.stat().st_size < 2:
            return False
        with open(p, "rb") as f:
            return f.read(2) == b"MZ"
    except (OSError, TypeError, ValueError):
        return False


def _is_usable_tool(path) -> bool:
    """.exe は MZ ヘッダまで確認する (破損exeを掴んで変換を全滅させない)。
    拡張子なし/.bat等のラッパーは存在とサイズだけを見る。"""
    if str(path).lower().endswith(".exe"):
        return _exe_healthy(path)
    return _is_usable_file(path)


def find_tool(name, configured=""):
    """tools/ -> 設定値 -> スクリプトと同じフォルダ -> PATH ->
    既知の配置 の順で探す。破損した .exe (MZなし・0バイト) は
    候補から外し、見つからなければ空文字を返す
    (存在しない設定値を返して「見つかった」と誤認させない)。"""
    bundled = SCRIPT_DIR / "tools" / f"{name}.exe"
    if _is_usable_tool(bundled):
        return str(bundled)
    if isinstance(configured, str) and configured \
            and _is_usable_tool(configured):
        return configured
    for cand in (SCRIPT_DIR / f"{name}.exe", SCRIPT_DIR / name):
        if _is_usable_tool(cand):
            return str(cand)
    found = shutil.which(name)
    if found and _is_usable_tool(found):
        return found
    for cand in TOOL_CANDIDATES.get(name, []):
        if _is_usable_tool(cand):
            return cand
    if name == "rar" and sys.platform == "win32":
        # インストール先を変えていてもレジストリから追従する
        try:
            import winreg
            for hive in (winreg.HKEY_LOCAL_MACHINE,
                         winreg.HKEY_CURRENT_USER):
                try:
                    with winreg.OpenKey(
                            hive,
                            "SOFTWARE\\Microsoft\\Windows\\"
                            "CurrentVersion\\App Paths\\WinRAR.exe") as key:
                        winrar = winreg.QueryValueEx(key, "")[0]
                except OSError:
                    continue
                cand = str(Path(winrar).parent / "rar.exe")
                if _is_usable_tool(cand):
                    return cand
        except Exception:
            pass
    return ""


def _norm_key(path) -> str:
    """重複排除・衝突チェック用の正規化キー。
    Path.resolve() で .. や . 、シンボリックリンクを解決し、
    normcase でWindowsの大文字小文字違いも吸収する。"""
    try:
        resolved = Path(path).resolve(strict=False)
    except (OSError, RuntimeError):
        resolved = Path(path).absolute()
    return os.path.normcase(str(resolved))


def _target_key(path) -> str:
    """登録対象の重複判定キー。/ と \\ の区切り差、末尾区切り、./ や ../、
    (Windowsでは) 大文字小文字の差を吸収する。"""
    p = str(path).strip().strip('"')
    # Windows形式の区切りをOSの区切りに寄せてから解決する
    # (POSIXでも "a\\b" と "a/b" を同一対象として扱う)
    return _norm_key(p.replace("\\", os.sep))


def dedupe_target_paths(paths, existing=()):
    """登録候補から、既存登録および候補内での重複を除いた
    (追加すべきパス文字列のリスト) を返す。表示は最初に現れた表記を残す。"""
    seen = {_target_key(p) for p in existing if str(p).strip()}
    added = []
    for p in paths:
        p = str(p).strip().strip('"')
        if not p:
            continue
        key = _target_key(p)
        if key in seen:
            continue
        seen.add(key)
        added.append(p)
    return added


def load_config():
    cfg = {}
    if CONFIG_PATH.is_file():
        try:
            loaded = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            # リスト/文字列等の非dictは設定として使えないので捨てる
            if isinstance(loaded, dict):
                cfg = loaded
        except Exception:
            cfg = {}
    for name in TOOL_CANDIDATES:
        configured = cfg.get(name, "")
        cfg[name] = find_tool(
            name, configured if isinstance(configured, str) else "")
    cfg.setdefault("effort", 7)
    cfg.setdefault("delete_original", True)
    cfg.setdefault("recursive", True)
    cfg.setdefault("skip_if_larger", True)
    cfg.setdefault("transplant_text", True)
    cfg.setdefault("transplant_phys", True)
    cfg.setdefault("no_confirm", False)
    cfg.setdefault("expand_palette", False)
    cfg.setdefault("discard_unknown_metadata", False)
    if cfg.get("archive_format") not in ("same", "zip", "7z", "rar"):
        cfg["archive_format"] = "same"
    if cfg.get("jobs") not in (1, 2, 4, "auto"):
        cfg["jobs"] = 1
    if cfg.get("archive_compression") not in ("normal", "store", "recovery"):
        cfg["archive_compression"] = "normal"
    if not isinstance(cfg.get("rewrite_refs"), bool):
        cfg["rewrite_refs"] = False
    if not isinstance(cfg.get("archive_cleanup"), bool):
        cfg["archive_cleanup"] = True
    return cfg


def save_config(cfg) -> bool:
    """config.json を一時ファイル+os.replace で原子的に保存する。
    途中で落ちても既存の設定を壊さない。成功したら True。"""
    tmp = _temp_sibling_path(CONFIG_PATH, "tmp")
    try:
        tmp.write_text(
            json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        if CONFIG_PATH.is_file():
            try:
                shutil.copymode(CONFIG_PATH, tmp)
            except OSError:
                pass
        _replace_with_retry(tmp, CONFIG_PATH, attempts=3, delay=0.2)
        return True
    except Exception:
        return False
    finally:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass


# ---------------------------------------------------------------------------
# ファイル形式の判定
# ---------------------------------------------------------------------------

@dataclass
class Item:
    path: Path
    kind: str  # "png"|"webp"|"jpeg"|"bmp"|"tga"|"pnm"|"qoi"|"jxl"(グレースケール化時)
    size: int
    status: str = "ready"  # ready | skip
    reason: str = ""
    has_text: bool = False
    webp_meta: dict = field(default_factory=dict)  # icc/exif/xmp の有無
    grayscale: bool = None  # TrueならJXLもグレースケール必須 (検証用)
    has_alpha: bool = None
    palette: bool = False  # パレット形式 (展開オプションONのときだけ対象)
    archive_times: tuple = None  # アーカイブの (ctime_ns, atime_ns, mtime_ns)
    # 走査時のstat (読み取りでatimeが更新される前に捕捉する)
    output_override: Path = None  # 形式変換したアーカイブの出力先

    @property
    def output(self) -> Path:
        if self.output_override is not None:
            return self.output_override
        if self.kind in ("jxl", "archive"):
            # グレースケール化・アーカイブ再圧縮は同じファイルを置き換える
            return self.path
        return self.path.with_suffix(".jxl")


# PNGカラータイプごとの正当なビット深度
_PNG_VALID_BITDEPTHS = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8),
                        4: (8, 16), 6: (8, 16)}


def classify_png(path: Path, expand_palette: bool = False):
    """(status, reason, has_text, grayscale, has_alpha) を返す。
    パレット形式 (カラータイプ3) は、展開オプションOFFならスキップし、
    ONなら展開対象として ready にする (無彩色かどうかは展開時に判定)。
    tRNS があるグレースケール/RGB/パレットは has_alpha=True
    (透明色が指定されている)。チャンク長はファイルサイズで検証し、
    IHDR は13バイト固定として読む (巨大な長さで過大readしない)。"""
    has_text = False
    grayscale = None
    has_alpha = None
    is_palette = False
    saw_plte = False
    saw_ihdr = False
    try:
        file_size = Path(path).stat().st_size
        with open(path, "rb") as f:
            if f.read(8) != b"\x89PNG\r\n\x1a\n":
                return "skip", "PNGシグネチャ不正", False, None, None
            pos = 8
            while pos + 8 <= file_size:
                f.seek(pos)
                head = f.read(8)
                if len(head) < 8:
                    break
                length = struct.unpack(">I", head[:4])[0]
                ctype = head[4:8]
                if pos + 12 + length > file_size:
                    return ("skip",
                            f"PNGチャンク {ctype!r} の長さが"
                            "ファイル末尾を超えている",
                            has_text, grayscale, has_alpha)
                if not saw_ihdr and ctype != b"IHDR":
                    return ("skip", "PNGの先頭チャンクがIHDRではない",
                            has_text, grayscale, has_alpha)
                if ctype == b"IHDR":
                    if saw_ihdr:
                        return ("skip", "PNGにIHDRが複数ある",
                                has_text, grayscale, has_alpha)
                    if length != 13:
                        return ("skip",
                                f"PNG IHDRの長さが不正 ({length} bytes)",
                                has_text, grayscale, has_alpha)
                    ihdr = f.read(13)
                    if len(ihdr) < 13:
                        return ("skip", "PNG IHDRを読み切れない",
                                has_text, grayscale, has_alpha)
                    saw_ihdr = True
                    width, height = struct.unpack(">II", ihdr[:8])
                    bitdepth, colortype = ihdr[8], ihdr[9]
                    if width == 0 or height == 0 or colortype not in \
                            _PNG_VALID_BITDEPTHS or bitdepth not in \
                            _PNG_VALID_BITDEPTHS[colortype]:
                        return ("skip",
                                "PNG IHDRの値が不正 "
                                f"({width}x{height} bitdepth={bitdepth} "
                                f"colortype={colortype})",
                                has_text, grayscale, has_alpha)
                    if colortype == 3:
                        if not expand_palette:
                            return ("skip", "パレット形式PNG", has_text,
                                    None, None)
                        is_palette = True
                        grayscale = None  # 展開結果で判定する
                        has_alpha = False  # tRNSがあれば後でTrue
                    else:
                        grayscale = colortype in (0, 4)
                        has_alpha = colortype in (4, 6)
                elif ctype == b"PLTE":
                    saw_plte = True
                elif ctype == b"tRNS":
                    # 透明色指定。グレースケール/RGB/パレットで有効
                    has_alpha = True
                elif ctype == b"acTL":
                    return ("skip", "アニメーションPNG", has_text,
                            grayscale, has_alpha)
                elif ctype in (b"tEXt", b"zTXt"):
                    has_text = True
                elif ctype == b"iTXt":
                    data = f.read(min(length, 128))
                    keyword = data.split(b"\x00", 1)[0]
                    if keyword != b"XML:com.adobe.xmp":
                        has_text = True
                elif ctype == b"IEND":
                    break
                pos += 12 + length
    except OSError as e:
        return "skip", f"読み取りエラー: {e}", False, None, None
    if not saw_ihdr:
        return "skip", "PNGにIHDRがない", has_text, None, None
    if is_palette and not saw_plte:
        return "skip", "パレット形式PNG (PLTEチャンクなし)", has_text, None, None
    return "ready", "", has_text, grayscale, has_alpha



def classify_webp(path: Path):
    """(status, reason, meta) を返す。meta は icc/exif/xmp の有無。
    チャンクヘッダだけをseek走査し、ファイル全体は読み込まない。"""
    meta = {"icc": False, "exif": False, "xmp": False}
    lossless = False
    lossy = False
    animated = False
    try:
        file_size = path.stat().st_size
        with open(path, "rb") as f:
            head = f.read(12)
            if len(head) < 12 or head[:4] != b"RIFF" or head[8:12] != b"WEBP":
                return "skip", "WebPシグネチャ不正", meta
            pos = 12
            while pos + 8 <= file_size:
                f.seek(pos)
                chead = f.read(8)
                if len(chead) < 8:
                    break
                fourcc = chead[:4]
                size = struct.unpack("<I", chead[4:8])[0]
                if pos + 8 + size > file_size:
                    return "skip", "WebPチャンクがファイル末尾を超えている", meta
                if fourcc == b"VP8X":
                    if size != 10:
                        return ("skip",
                                f"WebP VP8Xチャンクの長さが不正 ({size})",
                                meta)
                    flags = f.read(1)[0]
                    # 先に見つけた ICCP/EXIF/XMP チャンクの有無を
                    # VP8Xフラグで上書きして消さない (ORで蓄積する)
                    meta["icc"] = meta["icc"] or bool(flags & 0x20)
                    meta["exif"] = meta["exif"] or bool(flags & 0x08)
                    meta["xmp"] = meta["xmp"] or bool(flags & 0x04)
                    animated = animated or bool(flags & 0x02)
                elif fourcc == b"VP8L":
                    lossless = True
                elif fourcc == b"VP8 ":
                    lossy = True
                elif fourcc == b"ANIM":
                    animated = True
                elif fourcc == b"ICCP":
                    meta["icc"] = True
                elif fourcc == b"EXIF":
                    meta["exif"] = True
                elif fourcc == b"XMP ":
                    meta["xmp"] = True
                pos += 8 + size + (size & 1)
    except OSError as e:
        return "skip", f"読み取りエラー: {e}", meta
    if animated:
        return "skip", "アニメーションWebP", meta
    if lossless and not lossy:
        return "ready", "", meta
    if lossy:
        return "skip", "非可逆WebP", meta
    return "skip", "WebP形式を判定できない", meta

# ---------------------------------------------------------------------------
# BMP / TGA / PNM / QOI デコーダ (標準ライブラリのみ)
# パレット形式は色一覧表・番号をJXLに残せないため既定で対象外 (スキップ)。
# 展開オプションONのときだけ RGB/RGBA へ展開する (番号・表は保持されない)。
# 展開結果は中間PNGにして cjxl へ渡す。グレースケールはグレースケール
# PNGとして渡し、JXLもグレースケールになることを検証側で確認する。
# ---------------------------------------------------------------------------

class ImageDecodeError(Exception):
    """デコード不能・対象外形式。メッセージはそのまま表示できる理由。"""


@dataclass
class DecodedImage:
    width: int
    height: int
    mode: str  # "gray" | "gray_alpha" | "rgb" | "rgba"
    bitdepth: int  # 8 | 16
    rows: list  # 行ごとのサンプル列 (16bitはビッグエンディアン)
    keep_reasons: list = field(default_factory=list)  # 原本保持理由 (メタデータ等)
    icc: bytes = b""
    phys: bytes = b""  # PNG pHYs チャンク本体 (9バイト)
    # 全0アルファを未使用とみなしてよい場合だけ True。明示的にアルファを
    # 宣言した形式 (BMPのアルファマスク、TGAのアルファビット数・
    # gray+alpha・カラーマップのアルファ等) では False にし、全透明を
    # 不透明化しない。宣言のない32bit BMP/TGAの予約バイトだけが対象。
    zero_alpha_unused: bool = False
    bmp_ppm: tuple = ()  # BMP元の (xppm, yppm)。physで表せない片軸0等も保持
    extra_meta: list = field(default_factory=list)
    # uuid原文保存する追加メタデータ [(名前, bytes), ...]

    @property
    def channels(self) -> int:
        return {"gray": 1, "gray_alpha": 2, "rgb": 3, "rgba": 4}[self.mode]

    @property
    def grayscale(self) -> bool:
        return self.mode in ("gray", "gray_alpha")

    @property
    def has_alpha(self) -> bool:
        return self.mode in ("gray_alpha", "rgba")


def _sample_max(bitdepth: int) -> int:
    return (1 << bitdepth) - 1



def _samples_to_rows(pixels, bitdepth: int):
    rows = []
    for row in pixels:
        if bitdepth == 8:
            rows.append(bytes(v for px in row for v in px))
        else:
            rows.append(struct.pack(
                f">{sum(len(px) for px in row)}H",
                *(v for px in row for v in px)))
    return rows


def _channel_plane(row: bytes, channels: int, index: int,
                   sample_bytes: int) -> bytes:
    """インターリーブ行から1チャンネル分のバイト列を切り出す
    (タプル列へ全展開せずスライスで判定・抽出するため)。"""
    stride = channels * sample_bytes
    if sample_bytes == 1:
        return row[index::stride]
    out = bytearray(len(row) // channels)
    for k in range(sample_bytes):
        out[k::sample_bytes] = row[index * sample_bytes + k::stride]
    return bytes(out)


def _extract_channels(img: DecodedImage, indices) -> list:
    """指定チャンネルだけを残した行バイト列リストを返す。"""
    sample_bytes = img.bitdepth // 8
    rows = []
    for row in img.rows:
        out = bytearray(img.width * len(indices) * sample_bytes)
        for dst_index, src_index in enumerate(indices):
            plane = _channel_plane(row, img.channels, src_index,
                                   sample_bytes)
            if sample_bytes == 1:
                out[dst_index::len(indices)] = plane
            else:
                for k in range(sample_bytes):
                    out[dst_index * sample_bytes + k
                        ::len(indices) * sample_bytes] = \
                        plane[k::sample_bytes]
        rows.append(bytes(out))
    return rows


def _alpha_all(img: DecodedImage, alpha_index: int, value: int) -> bool:
    """アルファチャンネルが全ピクセル value か (平面比較のみ)。"""
    sample_bytes = img.bitdepth // 8
    want = value.to_bytes(sample_bytes, "big") * img.width
    return all(_channel_plane(row, img.channels, alpha_index,
                              sample_bytes) == want
               for row in img.rows)


def _is_achromatic(img: DecodedImage) -> bool:
    """RGB各平面が一致するか (無彩色判定、タプル展開なし)。"""
    sample_bytes = img.bitdepth // 8
    for row in img.rows:
        red = _channel_plane(row, img.channels, 0, sample_bytes)
        if red != _channel_plane(row, img.channels, 1, sample_bytes) \
                or red != _channel_plane(row, img.channels, 2,
                                         sample_bytes):
            return False
    return True


def _with_mode(img: DecodedImage, mode: str, rows) -> DecodedImage:
    return DecodedImage(img.width, img.height, mode, img.bitdepth, rows,
                        img.keep_reasons, img.icc, img.phys,
                        img.zero_alpha_unused, bmp_ppm=img.bmp_ppm)


def normalize_decoded(img: DecodedImage) -> DecodedImage:
    """不透明 (全て最大値) のアルファを落とし、全ピクセル無彩色なら
    グレースケール化する (グレースケールはグレースケールのまま保つ)。
    宣言のない予約バイトが全0のケース (zero_alpha_unused) も吸収するが、
    明示的に宣言された全0アルファ (全面透明) や、均一でも半透明な
    アルファは意味があるので落とさない。
    判定・抽出はチャンネル平面のスライスで行い、ピクセルごとの
    タプル列へは展開しない。"""
    maxv = _sample_max(img.bitdepth)
    if img.mode == "gray":
        return img
    if img.mode == "gray_alpha":
        if _alpha_all(img, 1, maxv) or \
                (img.zero_alpha_unused and _alpha_all(img, 1, 0)):
            return _with_mode(img, "gray", _extract_channels(img, (0,)))
        return img
    if img.mode == "rgba" and (_alpha_all(img, 3, maxv) or
                               (img.zero_alpha_unused
                                and _alpha_all(img, 3, 0))):
        img = _with_mode(img, "rgb", _extract_channels(img, (0, 1, 2)))
    if img.mode == "rgb" and _is_achromatic(img):
        return _with_mode(img, "gray", _extract_channels(img, (0,)))
    if img.mode == "rgba" and _is_achromatic(img):
        return _with_mode(img, "gray_alpha",
                          _extract_channels(img, (0, 3)))
    return img



def grayscale_decoded(img: DecodedImage) -> DecodedImage:
    """カラー画像を輝度 (BT.601: Y=0.299R+0.587G+0.114B) の
    グレースケールへ変換する。ピクセル値が変わる不可逆な変換。
    既にグレースケールならそのまま返す。アルファは保持する。
    ICCは色用プロファイルなので落とす (呼び出し側で原本保持を判断)。
    行バイト列から直接計算し、タプル列へは展開しない。"""
    if img.grayscale:
        return img
    rows = []
    if img.bitdepth == 8:
        ch = img.channels
        for row in img.rows:
            if ch == 4:
                out = bytearray(img.width * 2)
                out[0::2] = bytes(
                    (299 * r + 587 * g + 114 * b + 500) // 1000
                    for r, g, b in zip(row[0::4], row[1::4], row[2::4]))
                out[1::2] = row[3::4]
            else:
                out = bytes(
                    (299 * r + 587 * g + 114 * b + 500) // 1000
                    for r, g, b in zip(row[0::3], row[1::3], row[2::3]))
            rows.append(bytes(out))
    else:
        ch = img.channels
        for row in img.rows:
            vals = struct.unpack(f">{img.width * ch}H", row)
            if ch == 4:
                samples = []
                for i in range(0, len(vals), 4):
                    r, g, b, a = vals[i:i + 4]
                    samples.append(
                        (299 * r + 587 * g + 114 * b + 500) // 1000)
                    samples.append(a)
            else:
                samples = [
                    (299 * vals[i] + 587 * vals[i + 1]
                     + 114 * vals[i + 2] + 500) // 1000
                    for i in range(0, len(vals), 3)]
            rows.append(struct.pack(f">{len(samples)}H", *samples))
    mode = "gray_alpha" if img.mode == "rgba" else "gray"
    return DecodedImage(img.width, img.height, mode, img.bitdepth, rows,
                        list(img.keep_reasons), b"", img.phys,
                        img.zero_alpha_unused, bmp_ppm=img.bmp_ppm)



def decode_png_image(path: Path, expand_palette: bool = False) -> DecodedImage:
    """PNGを DecodedImage へ展開する (グレースケール化・パレット展開の中間生成用)。
    パレット形式は expand_palette=True のときだけ RGB/RGBA へ展開する
    (tRNSがあればアルファ付き。パレット番号・色一覧表は保持されない)。
    1/2/4bitグレースケールは8bitへ展開し、その際 tRNS の透明色も
    アルファへ展開する (透明を不透明化しない)。インターレースPNGは
    元のビット深度を保つ (8bitが16bit化しない)。"""
    width, height, bitdepth, colortype, palette, trns, rows = _read_png(path)
    if colortype == 3:
        if not expand_palette:
            raise ImageDecodeError("パレット形式PNG")
        entries = len(palette) // 3
        if entries == 0:
            raise ImageDecodeError("パレット形式PNG (PLTEチャンクなし)")
        out_rows = []
        for row in rows:
            out = bytearray()
            for px in _row_samples(row, width, 1, bitdepth):
                idx = px[0]
                if idx >= entries:
                    raise ImageDecodeError(
                        f"PNGパレット番号 {idx} が色一覧表 ({entries}色) の範囲外")
                out += palette[idx * 3:idx * 3 + 3]
                if trns:
                    out.append(trns[idx] if idx < len(trns) else 255)
            out_rows.append(bytes(out))
        mode = "rgba" if trns else "rgb"
        return normalize_decoded(DecodedImage(
            width, height, mode, 8, out_rows))
    if colortype == -1:
        # インターレース展開済みRGBA16 (bitdepthは元の深度)。
        # 元が8bit以下なら上位バイトが元の値そのものなので8bitへ戻す
        # (1/2/4bitは _scale 済みの8bit展開値、パレット色も同様)。
        if bitdepth <= 8:
            rows8 = [row[0::2] for row in rows]
            return normalize_decoded(
                DecodedImage(width, height, "rgba", 8, rows8))
        return normalize_decoded(
            DecodedImage(width, height, "rgba", 16, rows))
    if colortype == 0 and bitdepth < 8:
        # tRNSの透明色は元のサンプル値 (0..2^bitdepth-1) で指定される
        trns_gray = None
        if trns:
            if len(trns) < 2:
                raise ImageDecodeError("PNG tRNSチャンクが短すぎる")
            trns_gray = struct.unpack(">H", trns[:2])[0]
        out_rows = []
        for row in rows:
            out = bytearray()
            for px in _row_samples(row, width, 1, bitdepth):
                out.append(_scale(px[0], bitdepth) >> 8)
                if trns_gray is not None:
                    out.append(0 if px[0] == trns_gray else 255)
            out_rows.append(bytes(out))
        mode = "gray_alpha" if trns_gray is not None else "gray"
        return normalize_decoded(DecodedImage(
            width, height, mode, 8, out_rows))
    if colortype == 2 and trns:
        if len(trns) < 6:
            raise ImageDecodeError("PNG tRNSチャンクが短すぎる")
        trns_rgb = struct.unpack(">HHH", trns[:6])
        maxv = _sample_max(bitdepth)
        out_rows = []
        for row in rows:
            out = bytearray()
            for px in _row_samples(row, width, 3, bitdepth):
                alpha = 0 if px == trns_rgb else maxv
                if bitdepth == 8:
                    out += bytes((px[0], px[1], px[2], alpha))
                else:
                    out += struct.pack(">HHHH", px[0], px[1], px[2], alpha)
            out_rows.append(bytes(out))
        return normalize_decoded(DecodedImage(
            width, height, "rgba", bitdepth, out_rows))
    if colortype == 0 and trns:
        if len(trns) < 2:
            raise ImageDecodeError("PNG tRNSチャンクが短すぎる")
        trns_gray = struct.unpack(">H", trns[:2])[0]
        maxv = _sample_max(bitdepth)
        out_rows = []
        for row in rows:
            out = bytearray()
            for px in _row_samples(row, width, 1, bitdepth):
                alpha = 0 if px[0] == trns_gray else maxv
                if bitdepth == 8:
                    out += bytes((px[0], alpha))
                else:
                    out += struct.pack(">HH", px[0], alpha)
            out_rows.append(bytes(out))
        return normalize_decoded(DecodedImage(
            width, height, "gray_alpha", bitdepth, out_rows))
    mode = {0: "gray", 2: "rgb", 4: "gray_alpha", 6: "rgba"}[colortype]
    return normalize_decoded(
        DecodedImage(width, height, mode, bitdepth, rows))



def jpeg_component_count(path: Path):
    """JPEGのSOFからコンポーネント数を返す (1=グレースケール)。
    判定できなければ None。ヘッダだけをseek走査し、ファイル全体は
    読み込まない。連続する0xFFフィラーにも対応する。"""
    try:
        file_size = Path(path).stat().st_size
        with open(path, "rb") as f:
            if f.read(2) != b"\xff\xd8":
                return None
            pos = 2
            while pos < file_size:
                f.seek(pos)
                if f.read(1) != b"\xff":
                    return None
                # フィラー (連続0xFF) を読み飛ばしてマーカー本体を読む
                marker = 0xFF
                while marker == 0xFF:
                    byte = f.read(1)
                    if not byte:
                        return None
                    marker = byte[0]
                pos = f.tell()
                if marker == 0x00 or marker == 0xD8:
                    return None
                if marker == 0x01 or 0xD0 <= marker <= 0xD9:
                    if marker == 0xD9:  # EOI (SOFなし)
                        return None
                    continue
                if marker == 0xDA:  # SOS: SOFより前に来たら判定不能
                    return None
                head = f.read(2)
                if len(head) < 2:
                    return None
                length = struct.unpack(">H", head)[0]
                if length < 2 or pos + length > file_size:
                    return None
                if marker in _JPEG_SOF_MARKERS:
                    # length(2) precision(1) height(2) width(2) components(1)
                    if length < 8:
                        return None
                    sof = f.read(6)
                    if len(sof) < 6:
                        return None
                    return sof[5]
                pos += length
    except OSError:
        return None
    return None



# ---- ICCプロファイル / JPEGマーカー解析 (グレースケール化のメタデータ方針) ----

# ICCヘッダのデータ色空間 (16-19バイト) として知られている値。
# GRAY以外はカラー用プロファイルとしてグレースケール化で破棄する。
_ICC_KNOWN_COLOR_SPACES = {
    b"RGB ", b"CMYK", b"Lab ", b"XYZ ", b"YCbr", b"Yxy ", b"HSV ",
    b"HLS ", b"CMY ", b"2CLR", b"3CLR", b"4CLR", b"5CLR", b"6CLR",
    b"7CLR", b"8CLR", b"9CLR", b"ACLR", b"BCLR", b"CCLR", b"DCLR",
    b"ECLR", b"FCLR",
}


def icc_profile_color_space(profile: bytes):
    """ICCプロファイルの色空間を返す。b"GRAY" ならグレースケール用、
    既知のカラー色空間ならその値、判別できなければ None (未知扱い)。"""
    if not profile or len(profile) < 128:
        return None
    if profile[36:40] != b"acsp":
        return None
    declared = struct.unpack(">I", profile[:4])[0]
    if declared < 128 or declared > len(profile):
        return None
    space = profile[16:20]
    if space == b"GRAY":
        return space
    if space in _ICC_KNOWN_COLOR_SPACES:
        return space
    return None


_JPEG_SOF_MARKERS = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                     0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}


def parse_jpeg(data: bytes):
    """JPEGを解析する。返り値 dict:
      segments: 最初のSOSより前の [(marker, payload), ...]
      tail: SOS以降のバイト列 (スキャンデータ含め原文のまま)
      width/height/components: SOFの値 (無ければ None)
      trailing: EOI以降の余分なバイト列
      errors: 構造破損の説明リスト (空でなければ信頼できない)
    連続する0xFFフィラー、複数スキャン (プログレッシブ) に対応する。"""
    result = {"segments": [], "tail": b"", "width": None, "height": None,
              "components": None, "trailing": b"", "errors": []}
    if len(data) < 2 or data[:2] != b"\xff\xd8":
        result["errors"].append("JPEGシグネチャ (SOI) がありません")
        return result
    pos = 2
    tail_start = None
    eoi_seen = False
    while pos < len(data):
        if data[pos] != 0xFF:
            result["errors"].append(
                f"JPEGマーカー位置 {pos} が0xFFで始まっていません")
            return result
        seg_start = pos
        while pos < len(data) and data[pos] == 0xFF:
            pos += 1  # フィラー
        if pos >= len(data):
            result["errors"].append("JPEGがマーカー途中で終わっています")
            return result
        marker = data[pos]
        pos += 1
        if marker == 0x00:
            result["errors"].append("JPEGヘッダ部に0xFF00があります")
            return result
        if marker == 0xD9:  # EOI
            result["trailing"] = data[pos:]
            eoi_seen = True
            break
        if marker == 0xD8:
            result["errors"].append("JPEG内にSOIが再出現しています")
            return result
        if marker == 0x01 or 0xD0 <= marker <= 0xD7:
            if tail_start is None:
                result["segments"].append((marker, b""))
            continue
        if pos + 2 > len(data):
            result["errors"].append("JPEGセグメント長を読めません")
            return result
        length = struct.unpack(">H", data[pos:pos + 2])[0]
        if length < 2 or pos + length > len(data):
            result["errors"].append(
                f"JPEGセグメント 0xFF{marker:02X} の長さが不正です")
            return result
        payload = data[pos + 2:pos + length]
        seg_end = pos + length
        if marker in _JPEG_SOF_MARKERS:
            if length < 8:
                result["errors"].append("JPEG SOFセグメントが短すぎます")
                return result
            height, width = struct.unpack(">HH", payload[1:5])
            result["width"] = width
            result["height"] = height
            result["components"] = payload[5]
        if marker == 0xDA:  # SOS: 以降はスキャンデータ (原文保持)
            if tail_start is None:
                tail_start = seg_start
            # スキャンデータを辿って次のマーカーかEOIを探す
            i = seg_end
            next_pos = None
            while i < len(data):
                j = data.find(b"\xff", i)
                if j < 0 or j + 1 >= len(data):
                    i = len(data)
                    break
                nxt = data[j + 1]
                if nxt == 0x00 or 0xD0 <= nxt <= 0xD7:
                    i = j + 2  # エスケープ / リスタートマーカー
                    continue
                if nxt == 0xFF:
                    i = j + 1  # フィラー
                    continue
                next_pos = j
                break
            if next_pos is None:
                result["errors"].append("JPEGにEOIがありません")
                result["tail"] = data[tail_start:]
                return result
            pos = next_pos
            continue
        if tail_start is None:
            result["segments"].append((marker, payload))
        pos = seg_end
    else:
        result["errors"].append("JPEGにEOIがありません")
    if tail_start is not None:
        result["tail"] = data[tail_start:]
        # tail内のEOI以降は trailing として切り分ける
        if result["trailing"]:
            result["tail"] = result["tail"][:len(result["tail"])
                                             - len(result["trailing"])]
    elif eoi_seen:
        result["tail"] = b"\xff\xd9"
    if result["components"] is None:
        result["errors"].append("JPEGにSOFがありません")
    return result


def jpeg_info(path: Path):
    """(width, height, components) を返す。判定できなければ None。"""
    try:
        data = Path(path).read_bytes()
    except OSError:
        return None
    info = parse_jpeg(data)
    if info["errors"] or info["components"] is None:
        return None
    return info["width"], info["height"], info["components"]


def _jpeg_icc_profile(segments):
    """APP2 ICC_PROFILEセグメント群から (profile, 状態) を返す。
    状態: "none" (ICCなし) / "ok" / "broken" (分割情報が不正で判別不能)。"""
    chunks = []
    for marker, payload in segments:
        if marker == 0xE2 and payload.startswith(b"ICC_PROFILE\x00"):
            if len(payload) < 14:
                return None, "broken"
            chunks.append((payload[12], payload[13], payload[14:]))
    if not chunks:
        return None, "none"
    totals = {total for _seq, total, _body in chunks}
    seqs = sorted(seq for seq, _total, _body in chunks)
    if len(totals) != 1 or seqs != list(range(1, len(chunks) + 1)) \
            or totals.pop() != len(chunks):
        return None, "broken"
    chunks.sort(key=lambda c: c[0])
    return b"".join(body for _seq, _total, body in chunks), "ok"


def strip_jpeg_color_metadata(data: bytes, discard_unknown: bool = False):
    """グレースケールJPEGから色だけのメタデータを取り除く。
    (new_data, discarded, unknown, errors) を返す。
    - APP2 ICC: カラー用は破棄、GRAY用は保持、判別不能は未知
      (discard_unknown=True なら破棄して discarded に明示)。
    - JFIFサムネイル (カラー) は密度を残して除去、JFXX拡張は破棄。
    - APP2 MP Extension はオフセットが無効になるため未知扱い。
    - Adobe APP14 の transform がグレースケール用 (0) でなければ修正。
    EXIF/XMP/コメント等の他セグメントはそのまま保持する。"""
    info = parse_jpeg(data)
    if info["errors"]:
        return data, [], [], info["errors"]
    segments = info["segments"]
    profile, icc_state = _jpeg_icc_profile(segments)
    icc_space = icc_profile_color_space(profile) \
        if icc_state == "ok" else None
    discarded = []
    unknown = []
    out_segments = []
    icc_noted = False
    for marker, payload in segments:
        if marker == 0xE2 and payload.startswith(b"ICC_PROFILE\x00"):
            if icc_state == "ok" and icc_space == b"GRAY":
                out_segments.append((marker, payload))
            elif icc_state == "ok" and icc_space is not None:
                if not icc_noted:
                    discarded.append(
                        f"カラーICCプロファイル (APP2 ICC_PROFILE、"
                        f"色空間 {icc_space.decode('ascii', 'replace')})")
                    icc_noted = True
            elif discard_unknown:
                if not icc_noted:
                    discarded.append(
                        "判別できないICCプロファイル (APP2 ICC_PROFILE、"
                        "未知メタデータ破棄オプション)")
                    icc_noted = True
            else:
                if not icc_noted:
                    unknown.append(
                        "判別できないICCプロファイル (APP2 ICC_PROFILE)")
                    icc_noted = True
                out_segments.append((marker, payload))
            continue
        if marker == 0xE0 and payload.startswith(b"JFIF\x00"):
            if len(payload) < 14:
                unknown.append("壊れたJFIF APP0セグメント")
                out_segments.append((marker, payload))
                continue
            thumb_w, thumb_h = payload[12], payload[13]
            if thumb_w or thumb_h:
                # 密度等のヘッダは残し、カラーサムネイルだけ除去する
                fixed = payload[:12] + b"\x00\x00"
                out_segments.append((marker, fixed))
                discarded.append("JFIFカラーサムネイル (APP0)")
            else:
                out_segments.append((marker, payload))
            continue
        if marker == 0xE0 and payload.startswith(b"JFXX\x00"):
            discarded.append("JFIF拡張サムネイル (APP0 JFXX)")
            continue
        if marker == 0xE2 and payload.startswith(b"MP Extension\x00"):
            desc = ("MP Extension (APP2、書き換えでオフセットが"
                    "無効になるマルチピクチャ情報)")
            if discard_unknown:
                discarded.append(desc + " (未知メタデータ破棄オプション)")
            else:
                unknown.append(desc)
                out_segments.append((marker, payload))
            continue
        if marker == 0xEE and payload.startswith(b"Adobe"):
            if len(payload) >= 12 and payload[11] != 0:
                fixed = payload[:11] + b"\x00" + payload[12:]
                out_segments.append((marker, fixed))
                discarded.append(
                    "Adobe APP14 transform をグレースケール用 (0) に修正")
            else:
                out_segments.append((marker, payload))
            continue
        out_segments.append((marker, payload))
    trailing = info["trailing"]
    if trailing:
        if discard_unknown:
            discarded.append(
                f"JPEG末尾 (EOI以降) の余分なデータ {len(trailing)} bytes "
                "(未知メタデータ破棄オプション)")
            trailing = b""
        else:
            unknown.append(
                f"JPEG末尾 (EOI以降) の余分なデータ {len(trailing)} bytes")
    out = bytearray(b"\xff\xd8")
    for marker, payload in out_segments:
        if marker == 0x01 or 0xD0 <= marker <= 0xD7:
            out += bytes([0xFF, marker])
        else:
            out += bytes([0xFF, marker]) \
                + struct.pack(">H", len(payload) + 2) + payload
    out += info["tail"]
    out += trailing
    return bytes(out), discarded, unknown, []


def jpeg_preservation_problems(src_data: bytes, out_data: bytes):
    """EXIF/XMP/コメントが入力から出力へ残っているか確認し、
    残っていない項目の説明リストを返す。"""
    def collect(data):
        info = parse_jpeg(data)
        found = {"EXIF": [], "XMP": [], "コメント": []}
        for marker, payload in info["segments"]:
            if marker == 0xE1 and payload.startswith(b"Exif\x00\x00"):
                found["EXIF"].append(payload)
            elif marker == 0xE1 and (
                    payload.startswith(b"http://ns.adobe.com/xap/1.0/\x00")
                    or payload.startswith(
                        b"http://ns.adobe.com/xmp/extension/\x00")):
                found["XMP"].append(payload)
            elif marker == 0xFE:
                found["コメント"].append(payload)
        return found
    src_found = collect(src_data)
    out_found = collect(out_data)
    problems = []
    for key, payloads in src_found.items():
        remaining = list(out_found[key])
        for payload in payloads:
            if payload in remaining:
                remaining.remove(payload)
            else:
                problems.append(f"{key}がグレースケールJPEGに残っていない")
                break
    return problems


def jxl_has_jpeg_reconstruction(path: Path) -> bool:
    """JXLコンテナに jbrd (JPEG bitstream reconstruction data) ボックスが
    あるか。あれば djxl で元のJPEGをビット単位で復元できる。
    裸コーデストリーム・構造破損なら False。"""
    try:
        file_size = Path(path).stat().st_size
        with open(path, "rb") as f:
            if f.read(2) == b"\xff\x0a":
                return False
            return any(bt == b"jbrd"
                       for bt, _o, _h, _s in _scan_jxl_boxes(f, file_size))
    except Exception:
        return False


def decoded_pixel_hash(img: DecodedImage) -> str:
    """png_pixel_hash と同じ RGBA16 正規化ハッシュ。
    チャンネル平面のスライスで組み立て、タプル列へ展開しない
    (8bitはバイト複製が v*257 と一致する)。"""
    h = hashlib.sha256()
    h.update(f"{img.width}x{img.height}".encode())
    sample_bytes = img.bitdepth // 8
    # 出力RGBAの各チャンネルが元のどのチャンネルか (Noneは不透明)
    source = {"gray": (0, 0, 0, None), "gray_alpha": (0, 0, 0, 1),
              "rgb": (0, 1, 2, None), "rgba": (0, 1, 2, 3)}[img.mode]
    for row in img.rows:
        buf = bytearray(img.width * 8)
        for dst_index, src_index in enumerate(source):
            if src_index is None:
                buf[dst_index * 2::8] = b"\xff" * img.width
                buf[dst_index * 2 + 1::8] = b"\xff" * img.width
                continue
            plane = _channel_plane(row, img.channels, src_index,
                                   sample_bytes)
            if sample_bytes == 1:
                buf[dst_index * 2::8] = plane
                buf[dst_index * 2 + 1::8] = plane
            else:
                buf[dst_index * 2::8] = plane[0::2]
                buf[dst_index * 2 + 1::8] = plane[1::2]
        h.update(bytes(buf))
    return h.hexdigest()



def _png_chunk(ctype: bytes, body: bytes) -> bytes:
    return (struct.pack(">I", len(body)) + ctype + body
            + struct.pack(">I", zlib.crc32(ctype + body) & 0xFFFFFFFF))


def write_intermediate_png(path: Path, img: DecodedImage):
    """展開結果を中間PNGとして書く (グレースケールはカラータイプ0/4)。
    全行を結合した raw バイト列は作らず、行ごとに圧縮して書く。"""
    colortype = {"gray": 0, "rgb": 2, "gray_alpha": 4, "rgba": 6}[img.mode]
    ihdr = struct.pack(">IIBBBBB", img.width, img.height, img.bitdepth,
                       colortype, 0, 0, 0)
    comp = zlib.compressobj(6)
    parts = []
    for row in img.rows:
        parts.append(comp.compress(b"\x00"))
        parts.append(comp.compress(row))
    parts.append(comp.flush())
    idat = b"".join(parts)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(_png_chunk(b"IHDR", ihdr))
        if img.icc:
            f.write(_png_chunk(b"iCCP",
                               b"ICC\x00\x00" + zlib.compress(img.icc)))
        if img.phys:
            f.write(_png_chunk(b"pHYs", img.phys))
        f.write(_png_chunk(b"IDAT", idat))
        f.write(_png_chunk(b"IEND", b""))



def png_header_info(path: Path):
    """(width, height, bitdepth, colortype) を返す。読めなければ None。"""
    try:
        with open(path, "rb") as f:
            data = f.read(33)
        if len(data) < 33 or data[:8] != b"\x89PNG\r\n\x1a\n" \
                or data[12:16] != b"IHDR":
            return None
        width, height = struct.unpack(">II", data[16:24])
        return width, height, data[24], data[25]
    except OSError:
        return None


# ---- BMP ------------------------------------------------------------------

# BITMAPV5HEADER bV5CSType。PROFILE_EMBEDDED ('MBED') のときだけ
# bV5ProfileData/Size が埋め込みICCを指す。PROFILE_LINKED ('LINK') は
# 外部プロファイルファイルへのパス文字列なのでICCとして扱わない。
# DWORD値 (0x4D424544) が正規だが、バイト列 "MBED" のまま書くライタも
# あるため両表記を受ける (LINK側も同様に両表記を判定する)。
_BMP_PROFILE_EMBEDDED = {0x4D424544, 0x4445424D}
_BMP_PROFILE_LINKED = {0x4C494E4B, 0x4B4E494C}


def _bmp_header(data: bytes, expand_palette: bool = False):
    """BMPヘッダを解析する。対象外は ImageDecodeError(理由)。
    パレット形式 (1/4/8bit) は expand_palette=True のときだけ対象にする。
    ただしRLE圧縮パレットBMPは展開ONでも未対応 (理由付きでスキップ)。"""
    if len(data) < 54 or data[:2] != b"BM":
        raise ImageDecodeError("BMPシグネチャ不正")
    data_offset = struct.unpack_from("<I", data, 10)[0]
    header_size = struct.unpack_from("<I", data, 14)[0]
    if header_size not in (40, 52, 56, 108, 124):
        raise ImageDecodeError(f"未対応のBMPヘッダ (サイズ{header_size})")
    if len(data) < 14 + header_size:
        raise ImageDecodeError("BMPヘッダが途中で切れている")
    width = struct.unpack_from("<i", data, 18)[0]
    height_raw = struct.unpack_from("<i", data, 22)[0]
    planes, bpp = struct.unpack_from("<HH", data, 26)
    compression = struct.unpack_from("<I", data, 30)[0]
    xppm, yppm = struct.unpack_from("<ii", data, 38)
    colors_used = struct.unpack_from("<I", data, 46)[0] \
        if len(data) >= 50 else 0
    if planes != 1 or width <= 0 or height_raw == 0:
        raise ImageDecodeError("BMPヘッダ値が不正")
    if bpp in (1, 4, 8):
        if not expand_palette:
            raise ImageDecodeError(f"パレット形式BMP ({bpp}bit)")
        if compression in (1, 2):
            raise ImageDecodeError(
                f"RLE圧縮パレット形式BMP ({bpp}bit) は"
                "パレット展開でも未対応")
        if compression != 0:
            raise ImageDecodeError(
                f"未対応のパレット形式BMP圧縮方式 ({compression})")
    elif bpp not in (16, 24, 32):
        raise ImageDecodeError(f"未対応のBMP色深度 ({bpp}bit)")
    if compression == 1 or compression == 2:
        raise ImageDecodeError("RLE圧縮BMP")
    if compression not in (0, 3):
        raise ImageDecodeError(f"未対応のBMP圧縮方式 ({compression})")
    masks = None
    if compression == 3 or header_size >= 52:
        if len(data) >= 66:
            masks = struct.unpack_from("<III", data, 54)
        alpha_mask = 0
        if header_size >= 56 and len(data) >= 70:
            alpha_mask = struct.unpack_from("<I", data, 66)[0]
        masks = (masks or (0, 0, 0)) + (alpha_mask,)
    icc = b""
    linked_icc = b""
    icc_keep_reasons = []
    if header_size == 124:
        # BITMAPV5HEADER: bV5CSType は DIB+56 (ファイル70)、
        # bV5ProfileData/Size は DIB+112/116 (ファイル126/130)。
        # bV5ProfileData はDIB先頭からのオフセット。
        cs_type = struct.unpack_from("<I", data, 70)[0]
        profile_offset = struct.unpack_from("<I", data, 126)[0]
        profile_size = struct.unpack_from("<I", data, 130)[0]
        if profile_size and cs_type in _BMP_PROFILE_EMBEDDED:
            start = 14 + profile_offset
            if profile_offset >= header_size \
                    and start + profile_size <= len(data):
                icc = data[start:start + profile_size]
            else:
                icc_keep_reasons.append(
                    "BMPの埋め込みICCプロファイルの位置・サイズが不正で"
                    "引き継げない")
        elif profile_size and cs_type in _BMP_PROFILE_LINKED:
            # リンクICCのパス文字列はuuid原文保存で引き継ぐ
            start = 14 + profile_offset
            if profile_offset >= header_size \
                    and start + profile_size <= len(data):
                linked_icc = data[start:start + profile_size]
            else:
                icc_keep_reasons.append(
                    "BMPのリンクICCプロファイル (外部ファイル参照) を"
                    "引き継げない")
    return {"width": width, "height": abs(height_raw),
            "top_down": height_raw < 0, "bpp": bpp,
            "compression": compression, "data_offset": data_offset,
            "masks": masks, "xppm": xppm, "yppm": yppm, "icc": icc,
            "icc_keep_reasons": icc_keep_reasons,
            "header_size": header_size, "colors_used": colors_used,
            "palette": bpp in (1, 4, 8), "linked_icc": linked_icc,
            # V4/V5拡張ヘッダ (色空間・端点・ガンマ・インテント等) 原文
            "ext_header": (data[14:14 + header_size]
                           if header_size > 40 else b"")}


def _bmp_extra_meta(hdr):
    """BMPの追加メタデータをuuid原文保存用に返す。"""
    out = []
    if hdr.get("ext_header"):
        out.append(("BMPHeader", hdr["ext_header"]))
    if hdr.get("linked_icc"):
        out.append(("BMPLinkedICC", hdr["linked_icc"]))
    return out


def _decode_bmp_palette(data: bytes, hdr) -> DecodedImage:
    """1/4/8bitパレットBMPをRGBへ展開する (番号・色一覧表は保持されない)。
    パレット表は BGRA (予約バイトはアルファではないので無視) 形式。"""
    width, height, bpp = hdr["width"], hdr["height"], hdr["bpp"]
    pal_offset = 14 + hdr["header_size"]
    count = hdr["colors_used"]
    if not count:
        # 色数未指定時は原則 2^bpp 色だが、データ開始位置までに
        # 実際に置かれた表の分だけを使う短い表のファイルも吸収する
        available = (hdr["data_offset"] - pal_offset) // 4
        count = min(1 << bpp, available) if available > 0 else (1 << bpp)
    if count > 256:
        raise ImageDecodeError(f"BMPパレット色数が不正 ({count})")
    if pal_offset + count * 4 > len(data):
        raise ImageDecodeError("BMPパレット表が不足")
    palette = []
    for i in range(count):
        b, g, r = data[pal_offset + i * 4:pal_offset + i * 4 + 3]
        palette.append((r, g, b))
    stride = ((width * bpp + 31) // 32) * 4
    offset = hdr["data_offset"]
    if offset <= 0 or offset + stride * height > len(data):
        raise ImageDecodeError("BMPピクセルデータ不足")
    rows = []
    for y in range(height):
        src_y = y if hdr["top_down"] else height - 1 - y
        line = data[offset + src_y * stride:
                    offset + src_y * stride + stride]
        out = bytearray()
        for x in range(width):
            if bpp == 8:
                idx = line[x]
            elif bpp == 4:
                byte = line[x // 2]
                idx = byte >> 4 if x % 2 == 0 else byte & 0x0F
            else:  # 1bit, MSB first
                idx = (line[x // 8] >> (7 - x % 8)) & 1
            if idx >= count:
                raise ImageDecodeError(
                    f"BMPパレット番号 {idx} が色一覧表 ({count}色) の範囲外")
            out += bytes(palette[idx])
        rows.append(bytes(out))
    phys = b""
    if hdr["xppm"] > 0 and hdr["yppm"] > 0:
        phys = struct.pack(">IIB", hdr["xppm"], hdr["yppm"], 1)
    # パレット表の予約バイトはアルファではない (RGBとして展開済み)
    img = DecodedImage(width, height, "rgb", 8, rows,
                       list(hdr["icc_keep_reasons"]), hdr["icc"], phys,
                       bmp_ppm=(hdr["xppm"], hdr["yppm"]),
                       extra_meta=_bmp_extra_meta(hdr))
    return normalize_decoded(img)


def classify_bmp(path: Path, expand_palette: bool = False):
    try:
        with open(path, "rb") as f:
            _bmp_header(f.read(138), expand_palette)
    except ImageDecodeError as e:
        return "skip", str(e)
    except OSError as e:
        return "skip", f"読み取りエラー: {e}"
    return "ready", ""


def _mask_extract(value: int, mask: int) -> int:
    if not mask:
        return 255
    shift = (mask & -mask).bit_length() - 1
    maxv = mask >> shift
    v = (value & mask) >> shift
    return (v * 255 + maxv // 2) // maxv


def decode_bmp(path: Path, expand_palette: bool = False) -> DecodedImage:
    data = Path(path).read_bytes()
    hdr = _bmp_header(data, expand_palette)
    if hdr["palette"]:
        return _decode_bmp_palette(data, hdr)
    width, height, bpp = hdr["width"], hdr["height"], hdr["bpp"]
    masks = hdr["masks"]
    # 明示的なアルファ宣言 = V3以降 (ヘッダ56以上) のアルファマスク。
    # 宣言があれば全0アルファは全面透明として保持し、宣言のない
    # 32bitの予約バイト全0だけを未使用とみなす。
    explicit_alpha = hdr["header_size"] >= 56 and bool(masks) \
        and bool(masks[3])
    if masks is None or not any(masks[:3]):
        if bpp == 16:
            masks = (0x7C00, 0x03E0, 0x001F, 0)
        elif bpp == 32:
            masks = (0x00FF0000, 0x0000FF00, 0x000000FF, 0xFF000000)
        else:
            masks = (0, 0, 0, 0)
    bytes_pp = bpp // 8
    stride = ((width * bpp + 31) // 32) * 4
    offset = hdr["data_offset"]
    if offset <= 0 or offset + stride * height > len(data):
        raise ImageDecodeError("BMPピクセルデータ不足")
    rows = []
    for y in range(height):
        src_y = y if hdr["top_down"] else height - 1 - y
        line = data[offset + src_y * stride:
                    offset + src_y * stride + width * bytes_pp]
        out = bytearray()
        if bpp == 24:
            for i in range(0, len(line), 3):
                b, g, r = line[i], line[i + 1], line[i + 2]
                out += bytes((r, g, b))
            mode = "rgb"
        else:
            fmt = "<H" if bpp == 16 else "<I"
            has_alpha = bool(masks[3])
            for i in range(0, len(line), bytes_pp):
                value = struct.unpack_from(fmt, line, i)[0]
                r = _mask_extract(value, masks[0])
                g = _mask_extract(value, masks[1])
                b = _mask_extract(value, masks[2])
                if has_alpha:
                    out += bytes((r, g, b, _mask_extract(value, masks[3])))
                else:
                    out += bytes((r, g, b))
            mode = "rgba" if has_alpha else "rgb"
        rows.append(bytes(out))
    phys = b""
    if hdr["xppm"] > 0 and hdr["yppm"] > 0:
        phys = struct.pack(">IIB", hdr["xppm"], hdr["yppm"], 1)
    img = DecodedImage(width, height, mode, 8, rows,
                       list(hdr["icc_keep_reasons"]), hdr["icc"], phys,
                       zero_alpha_unused=not explicit_alpha,
                       bmp_ppm=(hdr["xppm"], hdr["yppm"]),
                       extra_meta=_bmp_extra_meta(hdr))
    return normalize_decoded(img)


# ---- TGA ------------------------------------------------------------------

def _expand_5bit(value: int) -> int:
    """5bit値を8bitへ展開する。切り捨て (value*255//31) ではなく
    ビット複製 (上位5bitに下位3bitを繰り返す) を使い、0->0 / 31->255
    を保ちながら中間値の誤差を小さくする。"""
    return (value << 3) | (value >> 2)


def _tga_header(data: bytes, expand_palette: bool = False):
    if len(data) < 18:
        raise ImageDecodeError("TGAヘッダ不足")
    id_len = data[0]
    cmap_type = data[1]
    image_type = data[2]
    cmap_start, cmap_length = struct.unpack_from("<HH", data, 3)
    cmap_depth = data[7]
    width, height = struct.unpack_from("<HH", data, 12)
    bpp = data[16]
    descriptor = data[17]
    colormapped = image_type in (1, 9)
    if cmap_type == 1 or colormapped:
        if not expand_palette:
            raise ImageDecodeError("パレット形式TGA (カラーマップ)")
        if cmap_type != 1:
            raise ImageDecodeError(
                "カラーマップ形式TGAだがカラーマップ表が無い")
        if cmap_length == 0 or cmap_depth not in (15, 16, 24, 32):
            raise ImageDecodeError(
                f"未対応のTGAカラーマップ (色数{cmap_length}/"
                f"深度{cmap_depth}bit)")
        if colormapped and bpp not in (8, 16):
            raise ImageDecodeError(
                f"未対応のTGAカラーマップ番号深度 ({bpp}bit)")
    elif cmap_type != 0:
        raise ImageDecodeError(f"未対応のTGAカラーマップ種別 ({cmap_type})")
    if image_type not in (1, 2, 3, 9, 10, 11):
        raise ImageDecodeError(f"未対応のTGA画像種別 ({image_type})")
    if width == 0 or height == 0:
        raise ImageDecodeError("TGAサイズが不正")
    if image_type in (2, 10) and bpp not in (16, 24, 32):
        raise ImageDecodeError(f"未対応のTGA色深度 ({bpp}bit)")
    if image_type in (3, 11) and bpp not in (8, 16):
        raise ImageDecodeError(f"未対応のTGAグレースケール深度 ({bpp}bit)")
    return {"id_len": id_len, "image_type": image_type, "width": width,
            "height": height, "bpp": bpp, "descriptor": descriptor,
            "rle": image_type in (9, 10, 11),
            "grayscale": image_type in (3, 11),
            "colormapped": colormapped, "cmap_type": cmap_type,
            "cmap_start": cmap_start, "cmap_length": cmap_length,
            "cmap_depth": cmap_depth}


def classify_tga(path: Path, expand_palette: bool = False):
    try:
        with open(path, "rb") as f:
            _tga_header(f.read(18), expand_palette)
    except ImageDecodeError as e:
        return "skip", str(e)
    except OSError as e:
        return "skip", f"読み取りエラー: {e}"
    return "ready", ""


def decode_tga(path: Path, expand_palette: bool = False) -> DecodedImage:
    data = Path(path).read_bytes()
    hdr = _tga_header(data, expand_palette)
    width, height, bpp = hdr["width"], hdr["height"], hdr["bpp"]
    bytes_pp = bpp // 8
    pos = 18 + hdr["id_len"]
    palette = []
    if hdr["cmap_type"] == 1:
        # カラーマップ表を読む (未使用でもピクセルデータ位置合わせのため)
        entry_bytes = (hdr["cmap_depth"] + 7) // 8
        need = hdr["cmap_length"] * entry_bytes
        body = data[pos:pos + need]
        if len(body) < need:
            raise ImageDecodeError("TGAカラーマップ表が不足")
        pos += need
        for i in range(hdr["cmap_length"]):
            e = body[i * entry_bytes:(i + 1) * entry_bytes]
            if hdr["cmap_depth"] == 24:
                palette.append((e[2], e[1], e[0]))
            elif hdr["cmap_depth"] == 32:
                palette.append((e[2], e[1], e[0], e[3]))
            else:  # 15/16bit ARGB1555
                value = struct.unpack("<H", e)[0]
                r = _expand_5bit((value >> 10) & 0x1F)
                g = _expand_5bit((value >> 5) & 0x1F)
                b = _expand_5bit(value & 0x1F)
                if hdr["cmap_depth"] == 16:
                    palette.append(
                        (r, g, b, 255 if value & 0x8000 else 0))
                else:
                    palette.append((r, g, b))
    total = width * height
    raw_pixels = []
    if hdr["rle"]:
        while len(raw_pixels) < total:
            if pos >= len(data):
                raise ImageDecodeError("TGA RLEデータ不足")
            packet = data[pos]
            pos += 1
            count = (packet & 0x7F) + 1
            if packet & 0x80:
                px = data[pos:pos + bytes_pp]
                if len(px) < bytes_pp:
                    raise ImageDecodeError("TGA RLEデータ不足")
                pos += bytes_pp
                raw_pixels.extend([px] * count)
            else:
                for _ in range(count):
                    px = data[pos:pos + bytes_pp]
                    if len(px) < bytes_pp:
                        raise ImageDecodeError("TGA RLEデータ不足")
                    pos += bytes_pp
                    raw_pixels.append(px)
        raw_pixels = raw_pixels[:total]
    else:
        need = total * bytes_pp
        body = data[pos:pos + need]
        if len(body) < need:
            raise ImageDecodeError("TGAピクセルデータ不足")
        raw_pixels = [body[i:i + bytes_pp]
                      for i in range(0, need, bytes_pp)]
        pos += need
    alpha_bits = hdr["descriptor"] & 0x0F
    pixels = []
    for px in raw_pixels:
        if hdr["colormapped"]:
            idx = int.from_bytes(px, "little") - hdr["cmap_start"]
            if idx < 0 or idx >= len(palette):
                raise ImageDecodeError(
                    f"TGAカラーマップ番号 {idx + hdr['cmap_start']} が"
                    f"色一覧表 ({len(palette)}色) の範囲外")
            pixels.append(palette[idx])
        elif hdr["grayscale"]:
            if bpp == 8:
                pixels.append((px[0],))
            else:
                pixels.append((px[0], px[1]))
        elif bpp == 24:
            pixels.append((px[2], px[1], px[0]))
        elif bpp == 32:
            pixels.append((px[2], px[1], px[0], px[3]))
        else:  # 16bit ARGB1555
            value = struct.unpack("<H", px)[0]
            r = _expand_5bit((value >> 10) & 0x1F)
            g = _expand_5bit((value >> 5) & 0x1F)
            b = _expand_5bit(value & 0x1F)
            if alpha_bits:
                pixels.append((r, g, b, 255 if value & 0x8000 else 0))
            else:
                pixels.append((r, g, b))
    if hdr["colormapped"]:
        mode = "rgba" if hdr["cmap_depth"] in (16, 32) else "rgb"
    elif hdr["grayscale"]:
        mode = "gray" if bpp == 8 else "gray_alpha"
    elif bpp == 24 or (bpp == 16 and not alpha_bits):
        mode = "rgb"
    else:
        mode = "rgba"
    rows_px = [pixels[y * width:(y + 1) * width] for y in range(height)]
    if not (hdr["descriptor"] & 0x20):  # 下原点 -> 上下反転
        rows_px.reverse()
    if hdr["descriptor"] & 0x10:  # 右原点 -> 左右反転
        rows_px = [list(reversed(row)) for row in rows_px]
    keep = []
    if hdr["id_len"]:
        keep.append("TGAのIDフィールドを引き継げない")
    if len(data) >= 26 and data[-18:] == b"TRUEVISION-XFILE.\x00":
        keep.append("TGAフッター/拡張領域を引き継げない")
    # 明示的なアルファ宣言がある形式では全0アルファ (全面透明) を保持する:
    # descriptorのアルファビット数>0、gray+alpha (16bitグレースケール)、
    # カラーマップ表のアルファ (16/32bit)。宣言のない32bitトゥルーカラーの
    # 4バイト目全0だけを未使用とみなす。
    zero_alpha_unused = not hdr["colormapped"] \
        and not hdr["grayscale"] and bpp == 32 and not alpha_bits
    img = DecodedImage(width, height, mode, 8,
                       _samples_to_rows(rows_px, 8), keep,
                       zero_alpha_unused=zero_alpha_unused)
    return normalize_decoded(img)


# ---- PNM (PBM/PGM/PPM/PAM) -------------------------------------------------

def _pnm_tokens(data: bytes, pos: int, count: int):
    """空白・コメントを読み飛ばして count 個のトークンを読む。
    (tokens, 次位置, コメントがあったか) を返す。"""
    tokens = []
    has_comment = False
    n = len(data)
    while len(tokens) < count:
        while pos < n:
            c = data[pos:pos + 1]
            if c == b"#":
                has_comment = True
                while pos < n and data[pos:pos + 1] not in (b"\n", b"\r"):
                    pos += 1
            elif c.isspace():
                pos += 1
            else:
                break
        if pos >= n:
            raise ImageDecodeError("PNMヘッダ不足")
        start = pos
        while pos < n and not data[pos:pos + 1].isspace() \
                and data[pos:pos + 1] != b"#":
            pos += 1
        tokens.append(data[start:pos])
    return tokens, pos, has_comment


def _pnm_header(data: bytes):
    if len(data) < 2 or data[:1] != b"P" or data[1:2] not in b"1234567":
        raise ImageDecodeError("PNMシグネチャ不正")
    magic = data[1:2].decode()
    if magic == "7":  # PAM
        # ENDHDR は行単位で探す。コメント行や値の中の "ENDHDR" 文字列に
        # 誤反応しないよう、コメント行を読み飛ばしながら1行ずつ見る。
        fields = {}
        has_comment = False
        pos = None
        offset = 0
        lines = data.split(b"\n")
        # split で失われる改行分を数えながら各行の開始位置を追う
        for index, raw_line in enumerate(lines):
            offset += len(raw_line) + 1
            if index == 0:
                continue  # "P7" 行
            line = raw_line.strip()
            if line.startswith(b"#"):
                has_comment = True
                continue
            if line == b"ENDHDR":
                pos = min(offset, len(data))
                break
            parts = line.split(None, 1)
            if len(parts) == 2:
                try:
                    fields[parts[0].decode("ascii").upper()] = \
                        parts[1].decode("ascii", "replace").strip()
                except UnicodeDecodeError:
                    raise ImageDecodeError("PAMヘッダ値が不正")
            elif line:
                raise ImageDecodeError("PAMヘッダ行が不正")
        if pos is None:
            raise ImageDecodeError("PAMヘッダ不足 (ENDHDRなし)")
        try:
            width = int(fields["WIDTH"])
            height = int(fields["HEIGHT"])
            depth = int(fields["DEPTH"])
            maxval = int(fields["MAXVAL"])
        except (KeyError, ValueError):
            raise ImageDecodeError("PAMヘッダ値が不正")
        tupltype = fields.get("TUPLTYPE", "").upper()
        return {"magic": magic, "width": width, "height": height,
                "depth": depth, "maxval": maxval, "tupltype": tupltype,
                "data_pos": pos, "has_comment": has_comment}
    if magic in ("1", "4"):  # PBM: maxvalなし
        tokens, pos, has_comment = _pnm_tokens(data, 2, 2)
        try:
            width, height = int(tokens[0]), int(tokens[1])
        except ValueError:
            raise ImageDecodeError("PNMヘッダ値が不正")
        return {"magic": magic, "width": width, "height": height,
                "depth": 1, "maxval": 1, "tupltype": "BLACKANDWHITE",
                "data_pos": pos, "has_comment": has_comment}
    tokens, pos, has_comment = _pnm_tokens(data, 2, 3)
    try:
        width, height, maxval = (int(tokens[0]), int(tokens[1]),
                                 int(tokens[2]))
    except ValueError:
        raise ImageDecodeError("PNMヘッダ値が不正")
    depth = 1 if magic in ("2", "5") else 3
    return {"magic": magic, "width": width, "height": height,
            "depth": depth, "maxval": maxval, "tupltype": "",
            "data_pos": pos, "has_comment": has_comment}


def _pnm_mode(hdr):
    magic, depth, tupltype = hdr["magic"], hdr["depth"], hdr["tupltype"]
    if magic in ("1", "4"):
        return "gray"
    if magic in ("2", "5"):
        return "gray"
    if magic in ("3", "6"):
        return "rgb"
    # PAM
    table = {"BLACKANDWHITE": (1, "gray"), "GRAYSCALE": (1, "gray"),
             "GRAYSCALE_ALPHA": (2, "gray_alpha"), "RGB": (3, "rgb"),
             "RGB_ALPHA": (4, "rgba")}
    if tupltype in table:
        want_depth, mode = table[tupltype]
        if depth != want_depth:
            raise ImageDecodeError(
                f"PAMのDEPTHとTUPLTYPEが不一致 ({depth}/{tupltype})")
        return mode
    if tupltype:
        raise ImageDecodeError(f"未対応のPAM TUPLTYPE ({tupltype})")
    mode = {1: "gray", 2: "gray_alpha", 3: "rgb", 4: "rgba"}.get(depth)
    if mode is None:
        raise ImageDecodeError(f"未対応のPAM DEPTH ({depth})")
    return mode


def classify_pnm(path: Path):
    try:
        with open(path, "rb") as f:
            data = f.read(1 << 20)
        hdr = _pnm_header(data)
        _pnm_mode(hdr)
        if hdr["width"] <= 0 or hdr["height"] <= 0:
            return "skip", "PNMサイズが不正"
        if hdr["maxval"] not in (1, 255, 65535):
            return "skip", f"PNMのmaxval {hdr['maxval']} は無劣化変換対象外"
    except ImageDecodeError as e:
        return "skip", str(e)
    except OSError as e:
        return "skip", f"読み取りエラー: {e}"
    return "ready", ""


def decode_pnm(path: Path) -> DecodedImage:
    data = Path(path).read_bytes()
    hdr = _pnm_header(data)
    mode = _pnm_mode(hdr)
    width, height, depth, maxval = (hdr["width"], hdr["height"],
                                    hdr["depth"], hdr["maxval"])
    if width <= 0 or height <= 0:
        raise ImageDecodeError("PNMサイズが不正")
    if maxval not in (1, 255, 65535):
        raise ImageDecodeError(
            f"PNMのmaxval {maxval} は無劣化変換対象外")
    bitdepth = 16 if maxval == 65535 else 8
    total = width * height * depth
    pos = hdr["data_pos"]
    values = []
    if hdr["magic"] in ("1", "2", "3"):  # ASCII
        tokens, _pos, comment2 = _pnm_tokens(data, pos, total)
        hdr["has_comment"] = hdr["has_comment"] or comment2
        try:
            values = [int(t) for t in tokens]
        except ValueError:
            raise ImageDecodeError("PNMピクセル値が不正")
    elif hdr["magic"] == "4":  # PBM packed
        if pos < len(data) and data[pos:pos + 1].isspace():
            pos += 1
        row_bytes = (width + 7) // 8
        body = data[pos:pos + row_bytes * height]
        if len(body) < row_bytes * height:
            raise ImageDecodeError("PNMピクセルデータ不足")
        for y in range(height):
            for x in range(width):
                byte = body[y * row_bytes + x // 8]
                values.append((byte >> (7 - x % 8)) & 1)
    else:  # binary PGM/PPM/PAM
        # P5/P6はヘッダ末尾の空白1バイトを読み飛ばす。PAM (P7) は
        # _pnm_header が ENDHDR 後の改行を消費済みなので再消費しない
        # (先頭ピクセルバイトが空白値でもずらさない)。
        if hdr["magic"] != "7" and pos < len(data) \
                and data[pos:pos + 1].isspace():
            pos += 1
        if maxval == 65535:
            need = total * 2
            body = data[pos:pos + need]
            if len(body) < need:
                raise ImageDecodeError("PNMピクセルデータ不足")
            values = list(struct.unpack(f">{total}H", body))
        else:
            body = data[pos:pos + total]
            if len(body) < total:
                raise ImageDecodeError("PNMピクセルデータ不足")
            values = list(body)
    if any(v < 0 or v > maxval for v in values):
        raise ImageDecodeError("PNMピクセル値がmaxvalを超えている")
    if hdr["magic"] in ("1", "4"):
        values = [0 if v else 255 for v in values]  # 1=黒, 0=白
    elif maxval == 1:
        values = [v * 255 for v in values]
    pixels = [tuple(values[i:i + depth])
              for i in range(0, total, depth)]
    rows_px = [pixels[y * width:(y + 1) * width] for y in range(height)]
    keep = []
    if hdr["has_comment"]:
        keep.append("PNMのコメントを引き継げない")
    img = DecodedImage(width, height, mode, bitdepth,
                       _samples_to_rows(rows_px, bitdepth), keep)
    return normalize_decoded(img)


# ---- QOI ------------------------------------------------------------------

def _qoi_header(data: bytes):
    if len(data) < 14 or data[:4] != b"qoif":
        raise ImageDecodeError("QOIシグネチャ不正")
    width, height = struct.unpack_from(">II", data, 4)
    channels, colorspace = data[12], data[13]
    if width == 0 or height == 0:
        raise ImageDecodeError("QOIサイズが不正")
    if channels not in (3, 4):
        raise ImageDecodeError(f"未対応のQOIチャンネル数 ({channels})")
    if colorspace not in (0, 1):
        raise ImageDecodeError(f"未対応のQOI色空間 ({colorspace})")
    return {"width": width, "height": height, "channels": channels,
            "colorspace": colorspace}


def classify_qoi(path: Path):
    try:
        with open(path, "rb") as f:
            _qoi_header(f.read(14))
    except ImageDecodeError as e:
        return "skip", str(e)
    except OSError as e:
        return "skip", f"読み取りエラー: {e}"
    return "ready", ""


def decode_qoi(path: Path) -> DecodedImage:
    data = Path(path).read_bytes()
    hdr = _qoi_header(data)
    width, height = hdr["width"], hdr["height"]
    total = width * height
    index = [(0, 0, 0, 0)] * 64
    r, g, b, a = 0, 0, 0, 255
    pixels = []
    pos = 14
    end = len(data) - 8  # 終端マーカー 00*7 01
    if end < pos or data[end:] != b"\x00" * 7 + b"\x01":
        raise ImageDecodeError("QOI終端マーカー不正")
    while len(pixels) < total:
        if pos >= end:
            raise ImageDecodeError("QOIデータ不足")
        tag = data[pos]
        pos += 1
        if tag == 0xFE:  # QOI_OP_RGB
            if pos + 3 > end:
                raise ImageDecodeError("QOIデータ不足")
            r, g, b = data[pos], data[pos + 1], data[pos + 2]
            pos += 3
            pixels.append((r, g, b, a))
        elif tag == 0xFF:  # QOI_OP_RGBA
            if pos + 4 > end:
                raise ImageDecodeError("QOIデータ不足")
            r, g, b, a = data[pos], data[pos + 1], data[pos + 2], data[pos + 3]
            pos += 4
            pixels.append((r, g, b, a))
        elif tag & 0xC0 == 0x00:  # QOI_OP_INDEX
            r, g, b, a = index[tag & 0x3F]
            pixels.append((r, g, b, a))
        elif tag & 0xC0 == 0x40:  # QOI_OP_DIFF
            r = (r + ((tag >> 4) & 0x03) - 2) & 0xFF
            g = (g + ((tag >> 2) & 0x03) - 2) & 0xFF
            b = (b + (tag & 0x03) - 2) & 0xFF
            pixels.append((r, g, b, a))
        elif tag & 0xC0 == 0x80:  # QOI_OP_LUMA
            if pos >= end:
                raise ImageDecodeError("QOIデータ不足")
            byte2 = data[pos]
            pos += 1
            dg = (tag & 0x3F) - 32
            dr = dg + ((byte2 >> 4) & 0x0F) - 8
            db = dg + (byte2 & 0x0F) - 8
            r = (r + dr) & 0xFF
            g = (g + dg) & 0xFF
            b = (b + db) & 0xFF
            pixels.append((r, g, b, a))
        else:  # QOI_OP_RUN
            run = (tag & 0x3F) + 1
            pixels.extend([(r, g, b, a)] * run)
        if tag & 0xC0 != 0xC0 or tag in (0xFE, 0xFF):
            index[(r * 3 + g * 5 + b * 7 + a * 11) % 64] = (r, g, b, a)
    if len(pixels) != total:
        raise ImageDecodeError("QOIピクセル数がサイズと一致しない")
    mode = "rgba" if hdr["channels"] == 4 else "rgb"
    if mode == "rgb":
        pixels = [px[:3] for px in pixels]
    rows_px = [pixels[y * width:(y + 1) * width] for y in range(height)]
    keep = []
    if hdr["colorspace"] == 1:
        keep.append("QOIの線形色空間を引き継ぎ確認できない")
    img = DecodedImage(width, height, mode, 8,
                       _samples_to_rows(rows_px, 8), keep)
    return normalize_decoded(img)


_DECODERS = {"bmp": decode_bmp, "tga": decode_tga,
             "pnm": decode_pnm, "qoi": decode_qoi}
_CLASSIFIERS = {"bmp": classify_bmp, "tga": classify_tga,
                "pnm": classify_pnm, "qoi": classify_qoi}


def _decode_kind(kind: str, path: Path, expand_palette: bool = False):
    """BMP/TGAはパレット展開フラグを渡してデコードする。"""
    if kind in ("bmp", "tga"):
        return _DECODERS[kind](path, expand_palette)
    return _DECODERS[kind](path)


def _is_palette_file(kind: str, path: Path) -> bool:
    """パレット形式かどうかをヘッダだけで判定する (ログ・表示用)。"""
    try:
        with open(path, "rb") as f:
            head = f.read(54)
    except OSError:
        return False
    if kind == "png":
        return len(head) >= 26 and head[12:16] == b"IHDR" and head[25] == 3
    if kind == "bmp":
        return len(head) >= 30 and head[:2] == b"BM" and \
            struct.unpack_from("<H", head, 28)[0] in (1, 4, 8)
    if kind == "tga":
        return len(head) >= 3 and (head[1] == 1 or head[2] in (1, 9))
    return False


def scan(roots, recursive: bool, transplant_text: bool = True,
         grayscale: bool = False, expand_palette: bool = False):
    """対象ファイル (複数フォルダ/ファイル可) を走査して Item のリストを返す。
    フォルダが重なっていても同じファイルは1回だけ対象にする。
    シンボリックリンクと実体が混在する場合は実体を残す
    (リンクだけの場合はスキップとして残す)。
    expand_palette=True のときだけパレット形式を対象に含める。"""
    if isinstance(roots, (str, Path)):
        roots = [roots]
    items = []
    candidates = []
    seen = {}  # 正規化キー -> candidates内の位置
    for root in roots:
        root = Path(root)
        if root.is_file() or (root.is_symlink()
                              and not root.is_dir()):
            # ファイル (リンク含む) はそのまま1件。フォルダへの
            # リンクは従来どおり中を走査する
            found = [root]
        elif recursive:
            found = []
            for dirpath, dirnames, filenames in os.walk(root):
                dirnames.sort()
                for fn in sorted(filenames):
                    found.append(Path(dirpath) / fn)
        elif root.is_dir():
            found = sorted(p for p in root.iterdir()
                           if p.is_file() or p.is_symlink())
        else:
            found = []
        for path in found:
            key = _norm_key(path)
            if key not in seen:
                seen[key] = len(candidates)
                candidates.append(path)
            elif candidates[seen[key]].is_symlink() \
                    and not path.is_symlink():
                # シンボリックリンクと実体が混在したら実体を残す
                # (リンク側を先に拾って実体を落とさない)
                candidates[seen[key]] = path

    for path in candidates:
        ext = path.suffix.lower()
        if ext in ARCHIVE_EXTS:
            kind = "archive"
        elif ext == ".jxl":
            # 既存JXLはグレースケール化のときだけ対象
            # (グレースケール化して同じファイルを置き換える)
            if not grayscale:
                continue
            kind = "jxl"
        elif ext not in TARGET_EXTS:
            continue
        else:
            kind = _EXT_KIND[ext]
        if path.is_symlink():
            items.append(Item(path, kind, 0, "skip", "シンボリックリンク"))
            continue
        try:
            path_stat = path.stat()
            size = path_stat.st_size
        except OSError as e:
            items.append(Item(path, kind, 0, "skip", f"statエラー: {e}"))
            continue
        if kind == "png":
            status, reason, has_text, png_grayscale, has_alpha = \
                classify_png(path, expand_palette)
            if status == "ready" and has_text and not transplant_text:
                status, reason = "skip", "テキストメタデータあり (移植オフ)"
            items.append(Item(path, "png", size, status, reason, has_text,
                              {}, png_grayscale, has_alpha,
                              palette=_is_palette_file("png", path)))
        elif kind == "webp":
            status, reason, meta = classify_webp(path)
            items.append(Item(path, "webp", size, status, reason, False, meta))
        elif kind == "jpeg":
            items.append(Item(path, "jpeg", size))
        elif kind == "jxl":
            items.append(Item(path, "jxl", size))
        elif kind == "archive":
            if _archive_magic_ok(path):
                items.append(Item(
                    path, "archive", size,
                    archive_times=(path_stat.st_ctime_ns,
                                   path_stat.st_atime_ns,
                                   path_stat.st_mtime_ns)))
            else:
                items.append(Item(path, "archive", size, "skip",
                                  "アーカイブ形式を判定できない"))
        else:
            if kind in ("bmp", "tga"):
                status, reason = _CLASSIFIERS[kind](path, expand_palette)
            else:
                status, reason = _CLASSIFIERS[kind](path)
            items.append(Item(path, kind, size, status, reason,
                              palette=_is_palette_file(kind, path)))

    # 出力名の衝突・既存 .jxl のチェック
    outputs = {}
    for it in items:
        if it.status == "ready" and it.kind not in ("jxl", "archive"):
            outputs.setdefault(_norm_key(it.output), []).append(it)
    for it in items:
        if it.status != "ready" or it.kind in ("jxl", "archive"):
            continue
        if len(outputs[_norm_key(it.output)]) > 1:
            it.status, it.reason = "skip", "出力名が衝突 (同名の別形式あり)"
        elif it.output.exists():
            it.status, it.reason = "skip", "同名の .jxl が既にある"
    return items


# GUIの2アクション: 同じ登録対象に対し「変換開始」か「グレースケール化」か
ACTION_CONVERT = "convert"
ACTION_GRAYSCALE = "grayscale"


def _validate_action(action):
    """未知のアクションを黙って変換扱いにせずエラーにする。"""
    if action not in (ACTION_CONVERT, ACTION_GRAYSCALE):
        raise ValueError(f"未知のアクション: {action!r}")
    return action


def scan_registered_targets(targets, action, recursive: bool,
                            transplant_text: bool = True,
                            expand_palette: bool = False):
    """登録済み対象 (ファイル/フォルダ) をアクションに応じて走査する。

    フォルダは走査規則どおり展開する。グレースケール化では既存 .jxl も
    対象に含め、通常変換では含めない。
    """
    _validate_action(action)
    return scan([Path(t) for t in targets], recursive, transplant_text,
                grayscale=(action == ACTION_GRAYSCALE),
                expand_palette=expand_palette)


def action_confirmation_message(action, ready, delete_original=False,
                                expand_palette=False,
                                discard_unknown_metadata=False,
                                archive_format="same"):
    """アクション実行前の確認ダイアログ本文。ready は対象 Item の列。"""
    _validate_action(action)
    total = sum(i.size for i in ready)
    palette_note = ""
    n_palette = sum(1 for i in ready if getattr(i, "palette", False))
    if expand_palette and n_palette:
        palette_note = (f"\nパレット形式 {n_palette}件は展開して処理します"
                        "(パレット番号・色一覧表は保持されません)。")
    if discard_unknown_metadata:
        palette_note += ("\n未知のメタデータは破棄して進めます"
                         "(破棄した内容はログに明示されます)。")
    if action == ACTION_GRAYSCALE:
        return (f"登録済み対象から {len(ready)}件 ({total:,} bytes) を"
                "グレースケール化します。\n"
                "同じ形式・同じファイル名のままその場で置き換え、"
                "JXL化はしません。\n"
                "JPEGは輝度無劣化ですがカラーには戻せず、"
                "JPEG以外は輝度変換のため元には戻せません。\n"
                "カラーページが混ざっていないか確認してください。"
                + palette_note + "\nよろしいですか?")
    msg = f"変換対象 {len(ready)}件 ({total:,} bytes) を変換します。"
    n_archive = sum(1 for i in ready if getattr(i, "kind", "") == "archive")
    if n_archive:
        fmt_label = {"zip": "zip形式", "7z": "7z形式"}.get(
            archive_format, "同じ形式")
        msg += (f"\nアーカイブ {n_archive}件は中身を変換して{fmt_label}で"
                "再圧縮し、元のアーカイブと置き換えます"
                "(形式が変わる場合は拡張子も変わり、元のアーカイブは"
                "削除されます。アーカイブと中身の日時は"
                "コピーされます)。")
    msg += palette_note
    if delete_original:
        msg += "\n検証に成功した元ファイルは削除されます。"
    return msg + "\nよろしいですか?"


def confirm_registered_action(action, ready, no_confirm=False,
                              delete_original=False, ask=None,
                              expand_palette=False,
                              discard_unknown_metadata=False,
                              archive_format="same"):
    """確認要否と結果を返す。グレースケール化は不可逆なため、
    確認省略オプションがオンでも必ず確認する。ask(title, message)->bool。"""
    _validate_action(action)
    if action == ACTION_CONVERT and no_confirm:
        return True
    if ask is None:
        raise ValueError("確認ダイアログ関数が必要です")
    title = "グレースケール化の確認" if action == ACTION_GRAYSCALE else "確認"
    return bool(ask(title, action_confirmation_message(
        action, ready, delete_original, expand_palette,
        discard_unknown_metadata, archive_format)))


# ---------------------------------------------------------------------------
# PNGピクセル比較 (検証用、標準ライブラリのみ)
# ---------------------------------------------------------------------------

class PngError(ImageDecodeError, ValueError):
    """PNG構造・デコードの破損。ImageDecodeError と ValueError の
    両方として捕まえられるよう多重継承する (呼び出し側の既存の
    except 節を壊さずに例外を統一するため)。"""


def _unfilter(raw: bytes, width_px: int, height: int, bpp: int, row_bytes: int):
    """フィルタ解除した行データのリストを返す。"""
    rows = []
    prev = bytearray(row_bytes)
    pos = 0
    for _ in range(height):
        if pos + 1 + row_bytes > len(raw):
            raise PngError("IDATデータ不足")
        ftype = raw[pos]
        line = bytearray(raw[pos + 1:pos + 1 + row_bytes])
        pos += 1 + row_bytes
        if ftype == 0:
            pass
        elif ftype == 1:  # Sub
            for i in range(bpp, row_bytes):
                line[i] = (line[i] + line[i - bpp]) & 0xFF
        elif ftype == 2:  # Up
            for i in range(row_bytes):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif ftype == 3:  # Average
            for i in range(row_bytes):
                left = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:  # Paeth
            for i in range(row_bytes):
                a = line[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pred = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pred) & 0xFF
        else:
            raise PngError(f"未知のフィルタ {ftype}")
        rows.append(bytes(line))
        prev = line
    return rows


def _read_png(path: Path):
    """(width, height, bitdepth, colortype, palette, trns, rows) を返す。
    rows はフィルタ解除済みの行バイト列。インターレースはRGBA16へ
    展開済みの行を返し、colortype=-1・bitdepth=元の深度とする
    (呼び出し側が8bit以下を8bitへ戻せるように)。
    破損はすべて PngError に統一する。IDATのzlib展開はIHDRから
    計算した正確な期待サイズを上限とし、それを超えたら破損とする。"""
    try:
        data = Path(path).read_bytes()
    except OSError as e:
        raise PngError(f"PNGを読み取れない: {e}") from e
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise PngError("PNGシグネチャ不正")
    pos = 8
    ihdr = None
    palette = b""
    trns = b""
    idat = bytearray()
    saw_iend = False
    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        ctype = data[pos + 4:pos + 8]
        if pos + 12 + length > len(data):
            raise PngError(
                f"PNGチャンク {ctype!r} の長さがファイル末尾を超えている")
        body = data[pos + 8:pos + 8 + length]
        if ihdr is None and ctype != b"IHDR":
            raise PngError("PNGの先頭チャンクがIHDRではない")
        if ctype == b"IHDR":
            if ihdr is not None:
                raise PngError("PNGにIHDRが複数ある")
            if length != 13:
                raise PngError(f"PNG IHDRの長さが不正 ({length} bytes)")
            ihdr = struct.unpack(">IIBBBBB", body)
        elif ctype == b"PLTE":
            if length % 3:
                raise PngError("PNG PLTEチャンクの長さが不正")
            palette = body
        elif ctype == b"tRNS":
            trns = body
        elif ctype == b"IDAT":
            idat += body
        elif ctype == b"IEND":
            saw_iend = True
            break
        pos += 12 + length
    if ihdr is None:
        raise PngError("IHDRなし")
    if not saw_iend:
        raise PngError("IENDなし")
    if not idat:
        raise PngError("IDATなし")
    width, height, bitdepth, colortype, comp, filt, interlace = ihdr
    if width == 0 or height == 0:
        raise PngError(f"PNGサイズが不正 ({width}x{height})")
    if colortype not in _PNG_VALID_BITDEPTHS or \
            bitdepth not in _PNG_VALID_BITDEPTHS[colortype]:
        raise PngError(
            f"PNGのカラータイプ/ビット深度の組み合わせが不正 "
            f"(colortype={colortype} bitdepth={bitdepth})")
    if comp != 0 or filt != 0 or interlace not in (0, 1):
        raise PngError(
            f"PNG IHDRの圧縮/フィルタ/インターレース値が不正 "
            f"({comp}/{filt}/{interlace})")
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[colortype]
    bits_per_px = channels * bitdepth
    bpp = max(1, bits_per_px // 8)

    def row_bytes_for(w):
        return (w * bits_per_px + 7) // 8

    passes = [(0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4),
              (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2)]
    if interlace:
        expected = 0
        for x0, y0, dx, dy in passes:
            pw = max(0, (width - x0 + dx - 1) // dx)
            ph = max(0, (height - y0 + dy - 1) // dy)
            if pw and ph:
                expected += ph * (1 + row_bytes_for(pw))
    else:
        expected = height * (1 + row_bytes_for(width))
    del data  # IDAT本体はコピー済み。展開前に全体を解放する
    try:
        raw = _zlib_decompress_capped(idat, expected)
    except ValueError as e:
        raise PngError(f"IDAT展開失敗: {e}") from e
    if len(raw) != expected:
        raise PngError(
            f"IDAT展開サイズが期待と一致しない ({len(raw)} != {expected})")

    if not interlace:
        rows = _unfilter(raw, width, height, bpp, row_bytes_for(width))
        return width, height, bitdepth, colortype, palette, trns, rows

    # Adam7: サンプル単位で展開し、全ピクセルをRGBA16正規化して返す
    pixels = [[None] * width for _ in range(height)]
    offset = 0
    for x0, y0, dx, dy in passes:
        pw = max(0, (width - x0 + dx - 1) // dx)
        ph = max(0, (height - y0 + dy - 1) // dy)
        if pw == 0 or ph == 0:
            continue
        rb = row_bytes_for(pw)
        chunk = raw[offset:offset + ph * (1 + rb)]
        offset += ph * (1 + rb)
        prows = _unfilter(chunk, pw, ph, bpp, rb)
        for j, row in enumerate(prows):
            samples = _row_samples(row, pw, channels, bitdepth)
            y = y0 + j * dy
            for i, sample in enumerate(samples):
                pixels[y][x0 + i * dx] = sample
    rows = []
    for y in range(height):
        if any(sample is None for sample in pixels[y]):
            raise PngError("インターレースPNGのピクセルが不足している")
        rows.append(_samples_to_rgba16(pixels[y], bitdepth, colortype,
                                        palette, trns))
    # 正規化済みであることを示すため colortype=-1 (bitdepthは元の深度)
    return width, height, bitdepth, -1, b"", b"", rows



def _row_samples(row: bytes, width: int, channels: int, bitdepth: int):
    """1行分のサンプルをピクセルごとのタプルで返す。
    行が短ければ IndexError ではなく PngError。"""
    need = (width * channels * bitdepth + 7) // 8
    if len(row) < need:
        raise PngError("PNG行データ不足")
    if bitdepth == 8:
        return [tuple(row[i * channels:(i + 1) * channels])
                for i in range(width)]
    if bitdepth == 16:
        vals = struct.unpack(f">{width * channels}H",
                             row[:width * channels * 2])
        return [tuple(vals[i * channels:(i + 1) * channels])
                for i in range(width)]
    # 1/2/4 bit (channels=1 のみ)
    per_byte = 8 // bitdepth
    mask = (1 << bitdepth) - 1
    out = []
    for i in range(width):
        byte = row[i // per_byte]
        shift = 8 - bitdepth * (i % per_byte + 1)
        out.append(((byte >> shift) & mask,))
    return out


def _scale(v: int, bitdepth: int) -> int:
    if bitdepth == 16:
        return v
    return v * 65535 // ((1 << bitdepth) - 1)


def _samples_to_rgba16(samples, bitdepth, colortype, palette, trns) -> bytes:
    out = bytearray()
    trns_gray = struct.unpack(">H", trns[:2])[0] if colortype == 0 and len(trns) >= 2 else None
    trns_rgb = struct.unpack(">HHH", trns[:6]) if colortype == 2 and len(trns) >= 6 else None
    for s in samples:
        if colortype == 0:
            g = _scale(s[0], bitdepth)
            a = 0 if (trns_gray is not None and s[0] == trns_gray) else 65535
            rgba = (g, g, g, a)
        elif colortype == 2:
            a = 0 if (trns_rgb is not None and tuple(s) == trns_rgb) else 65535
            rgba = (_scale(s[0], bitdepth), _scale(s[1], bitdepth),
                    _scale(s[2], bitdepth), a)
        elif colortype == 3:
            idx = s[0]
            if idx * 3 + 3 > len(palette):
                raise PngError(
                    f"PNGパレット番号 {idx} が色一覧表の範囲外")
            r, g, b = palette[idx * 3:idx * 3 + 3]
            a = trns[idx] if idx < len(trns) else 255
            rgba = (r * 257, g * 257, b * 257, a * 257)
        elif colortype == 4:
            g = _scale(s[0], bitdepth)
            rgba = (g, g, g, _scale(s[1], bitdepth))
        elif colortype == 6:
            rgba = tuple(_scale(v, bitdepth) for v in s)
        else:
            raise PngError(f"未知のカラータイプ {colortype}")
        out += struct.pack(">HHHH", *rgba)
    return bytes(out)


def png_pixel_hash(path: Path) -> str:
    """ピクセル内容のハッシュ。形式が違っても同じピクセルなら一致するよう
    RGBA16へ正規化する。ただし高速化のため、よくある形式は行単位で処理する。"""
    width, height, bitdepth, colortype, palette, trns, rows = _read_png(path)
    h = hashlib.sha256()
    h.update(f"{width}x{height}".encode())
    if colortype == -1:  # インターレース展開済みRGBA16
        for row in rows:
            h.update(row)
        return h.hexdigest()
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[colortype]
    # 高速パス: RGB/RGBA 8bitでtRNSなし -> 8bitのままRGBA化して比較
    # (相手が16bitでも _scale 8bit = v*257 なので、16bit側と揃えるため
    #  ここでは全てRGBA16に寄せる。8bitはバイト複製で高速化できる)
    for row in rows:
        if colortype == 6 and bitdepth == 16:
            h.update(row)  # 既にRGBA16そのもの
        elif colortype == 2 and bitdepth == 16 and not trns:
            buf = bytearray(width * 8)
            for c in range(6):
                buf[c::8] = row[c::6]
            buf[6::8] = b"\xff" * width
            buf[7::8] = b"\xff" * width
            h.update(bytes(buf))
        elif colortype == 0 and bitdepth == 8 and not trns:
            buf = bytearray(width * 8)
            for c in range(3):
                buf[c * 2::8] = row
                buf[c * 2 + 1::8] = row
            buf[6::8] = b"\xff" * width
            buf[7::8] = b"\xff" * width
            h.update(bytes(buf))
        elif colortype == 4 and bitdepth == 8:
            buf = bytearray(width * 8)
            gray, alpha = row[0::2], row[1::2]
            for c in range(3):
                buf[c * 2::8] = gray
                buf[c * 2 + 1::8] = gray
            buf[6::8] = alpha
            buf[7::8] = alpha
            h.update(bytes(buf))
        elif colortype == 0 and bitdepth == 16 and not trns:
            buf = bytearray(width * 8)
            for c in range(3):
                buf[c * 2::8] = row[0::2]
                buf[c * 2 + 1::8] = row[1::2]
            buf[6::8] = b"\xff" * width
            buf[7::8] = b"\xff" * width
            h.update(bytes(buf))
        elif colortype == 4 and bitdepth == 16:
            buf = bytearray(width * 8)
            for c in range(3):
                buf[c * 2::8] = row[0::4]
                buf[c * 2 + 1::8] = row[1::4]
            buf[6::8] = row[2::4]
            buf[7::8] = row[3::4]
            h.update(bytes(buf))
        elif colortype == 6 and bitdepth == 8:
            buf = bytearray(width * 8)
            for c in range(4):
                plane = row[c::4]
                buf[c * 2::8] = plane
                buf[c * 2 + 1::8] = plane
            h.update(bytes(buf))
        elif colortype == 2 and bitdepth == 8 and not trns:
            buf = bytearray(width * 8)
            for c in range(3):
                plane = row[c::3]
                buf[c * 2::8] = plane
                buf[c * 2 + 1::8] = plane
            buf[6::8] = b"\xff" * width
            buf[7::8] = b"\xff" * width
            h.update(bytes(buf))
        else:
            samples = _row_samples(row, width, channels, bitdepth)
            h.update(_samples_to_rgba16(samples, bitdepth, colortype,
                                         palette, trns))
    return h.hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------------------
# 変換
# ---------------------------------------------------------------------------

@dataclass
class Options:
    cjxl: str
    djxl: str
    dwebp: str
    webpmux: str
    jpegtran: str = ""
    cwebp: str = ""
    sevenzip: str = ""  # 7z.exe (7zアーカイブ用)
    rar: str = ""  # rar.exe (RAR再圧縮用。WinRAR所有者のみ)
    grayscale: bool = False  # 手動グレースケール化アクション
    expand_palette: bool = False  # パレット形式をRGB/RGBAへ展開して変換
    # 未知メタデータを破棄してグレースケール化を進める (既定OFF:
    # 未知メタデータがあれば置き換え中止・原本保持)
    discard_unknown_metadata: bool = False
    effort: int = 7
    delete_original: bool = True
    skip_if_larger: bool = True
    transplant_text: bool = True
    # PNG pHYs (解像度) をEXIFタグ+uuid原文保存でJXLへ移植する
    transplant_phys: bool = True
    # アーカイブ再圧縮形式: "same"=元の形式 / "zip" / "7z" / "rar"
    archive_format: str = "same"
    # 並列数: 1 / 2 / 4 / "auto" (CPU数-2、上限8)。アーカイブは
    # 常に1件ずつ順に処理する
    jobs: object = 1
    # アーカイブ再圧縮時の圧縮: "normal" / "store" (無圧縮) /
    # "recovery" (RARのリカバリーレコード付き。
    # 中身がJXLで圧縮済みのため無圧縮でもほぼ同サイズで速い)
    archive_compression: str = "normal"
    # HTML/TXT内の画像参照 (xxx.png等) を、対応するJXLが存在する
    # 場合に xxx.jxl へ書き換える
    rewrite_refs: bool = False
    # アーカイブのトップフォルダ除去とゴミファイル・空フォルダ除去
    archive_cleanup: bool = True
    rewrite_roots: tuple = ()
    recursive: bool = True
    # 外部コマンド1回あたりの上限秒。effort 9 の大きな画像でも足りるよう
    # 長めに取るが、無限に固まることは防ぐ。0以下で無制限。
    subprocess_timeout: float = 3600.0



# ---------------------------------------------------------------------------
# PNGテキストメタデータの移植 (XMP + uuidボックス原文保存)
# ---------------------------------------------------------------------------

# uuidボックスの識別子 (このツール専用)
_TEXT_UUID = bytes.fromhex("a3f5c8e27b1d4e6a9c2f1d8b5a7e3f40")
_TEXT_MAGIC = b"PNGTEXT1"
_XMP_NS = "https://example.invalid/png-text/1.0/"


def read_png_text_chunks(path: Path):
    """PNG内の tEXt/zTXt/iTXt チャンクを [(type, data), ...] で返す (原文)。
    チャンク長がファイル末尾を超える等の破損は PngError。"""
    chunks = []
    file_size = path.stat().st_size
    with open(path, "rb") as f:
        if f.read(8) != b"\x89PNG\r\n\x1a\n":
            return chunks
        pos = 8
        while pos + 8 <= file_size:
            f.seek(pos)
            head = f.read(8)
            length = struct.unpack(">I", head[:4])[0]
            ctype = head[4:8]
            if pos + 12 + length > file_size:
                raise PngError(
                    f"PNGチャンク {ctype!r} の長さがファイル末尾を超えています")
            if ctype in (b"tEXt", b"zTXt", b"iTXt"):
                data = f.read(length)
                if len(data) != length:
                    raise PngError("PNGテキストチャンクを読み切れませんでした")
                chunks.append((ctype.decode("ascii"), data))
            pos += 12 + length
            if ctype == b"IEND":
                break
    return chunks


def parse_text_chunk_ex(ctype: str, data: bytes):
    """(keyword, text, error) を返す。error は None か解析失敗の説明。
    失敗を空文字に握りつぶさず、呼び出し側が警告・原本保持を判断できるようにする。"""
    keyword = data.split(b"\x00", 1)[0].decode("latin-1", "replace")
    try:
        kw_raw, rest = data.split(b"\x00", 1)
        keyword = kw_raw.decode("latin-1")
        if ctype == "tEXt":
            return keyword, rest.decode("latin-1"), None
        if ctype == "zTXt":
            if not rest:
                raise ValueError("圧縮方式バイトがありません")
            if rest[0] != 0:
                raise ValueError(f"未知の圧縮方式 {rest[0]}")
            return keyword, _zlib_decompress_capped(
                rest[1:], _MAX_METADATA_DECOMPRESSED).decode("latin-1"), None
        if ctype == "iTXt":
            if len(rest) < 2:
                raise ValueError("iTXtヘッダが短すぎます")
            comp_flag, comp_method = rest[0], rest[1]
            if comp_method != 0:
                raise ValueError(f"未知の圧縮方式 {comp_method}")
            rest = rest[2:]
            _lang, rest = rest.split(b"\x00", 1)
            _translated, text = rest.split(b"\x00", 1)
            if comp_flag:
                text = _zlib_decompress_capped(
                    text, _MAX_METADATA_DECOMPRESSED)
            # 不正UTF-8は置換せずエラーとして表面化する
            return keyword, text.decode("utf-8"), None
        return keyword, "", f"未知のテキストチャンク種別 {ctype}"
    except Exception as e:
        return keyword, "", f"{ctype}チャンク「{keyword}」の解析失敗: {e}"



def is_xmp_chunk(chunk) -> bool:
    return chunk[0] == "iTXt" and \
        chunk[1].split(b"\x00", 1)[0] == b"XML:com.adobe.xmp"


def is_raw_profile_chunk(chunk) -> bool:
    # ImageMagick形式。cjxlがEXIF/XMPとして引き継ぐので移植対象から外す
    return chunk[1].split(b"\x00", 1)[0].startswith(b"Raw profile type")


def _xml_escape(text: str) -> str:
    """XML 1.0の要素テキスト用エスケープ。
    補助平面 (U+10000以降、絵文字等) はそのまま出す。CRは生出力すると
    XMLの改行正規化でLFに化けて検証が不一致になるため数値文字参照に
    する (参照は正規化されない)。XML 1.0で表せない制御文字
    (TAB/LF/CR以外のC0、U+FFFE/U+FFFF、サロゲート) は数値文字参照でも
    不正になるため U+FFFD に置換する (原文はuuidボックスに残る)。"""
    out = []
    for ch in text:
        o = ord(ch)
        if ch == "&":
            out.append("&amp;")
        elif ch == "<":
            out.append("&lt;")
        elif ch == ">":
            out.append("&gt;")
        elif o == 13:
            out.append("&#xD;")
        elif o in (9, 10) or 0x20 <= o <= 0xD7FF \
                or 0xE000 <= o <= 0xFFFD or 0x10000 <= o <= 0x10FFFF:
            out.append(ch)
        else:
            out.append("\uFFFD")
    return "".join(out)


def _xml_well_formed(data: bytes) -> bool:
    """XMLとして整形式か (パーサで実際に読めるか) を確認する。"""
    import xml.etree.ElementTree as ET
    try:
        ET.fromstring(data)
        return True
    except Exception:
        return False


def build_transplant_xmp(transplant, all_chunks):
    """テキストチャンクをXMP化する。既存XMPがあればそこへ追記する。
    (xmp_bytes, warnings) を返す。生成物は必ずXMLパーサで整形式を検証し、
    既存XMPへの追記が壊れる場合は新規パケットへフォールバックする
    (既存XMP原文はuuidボックスに残る)。解析失敗チャンクはXMPへ入れず警告する。"""
    warnings = []
    items = []
    for ctype, data in transplant:
        keyword, text, err = parse_text_chunk_ex(ctype, data)
        if err:
            warnings.append(err + " (XMP移植から除外、原文はuuidに保存)")
            continue
        items.append(
            "<rdf:li rdf:parseType=\"Resource\">"
            f"<pngtext:Keyword>{_xml_escape(keyword)}</pngtext:Keyword>"
            f"<pngtext:Text>{_xml_escape(text)}</pngtext:Text>"
            "</rdf:li>")
    desc = (f'<rdf:Description rdf:about="" xmlns:pngtext="{_XMP_NS}">'
            "<pngtext:TextChunks><rdf:Bag>"
            + "".join(items) +
            "</rdf:Bag></pngtext:TextChunks></rdf:Description>")
    packet = ('<?xpacket begin="\uFEFF" id="W5M0MpCehiHzreSzNTczkc9d"?>'
              '<x:xmpmeta xmlns:x="adobe:ns:meta/">'
              '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
              + desc +
              "</rdf:RDF></x:xmpmeta>"
              '<?xpacket end="w"?>')
    packet_bytes = packet.encode("utf-8")
    if not _xml_well_formed(packet_bytes):
        # 自前生成が壊れることは想定外。壊れたXMPを渡すより移植を諦める
        warnings.append("生成XMPが整形式でないためXMP移植を中止しました")
        return None, warnings
    existing = None
    for chunk in all_chunks:
        if is_xmp_chunk(chunk):
            _kw, existing, err = parse_text_chunk_ex(*chunk)
            if err:
                warnings.append(err + " (既存XMPへの追記を中止)")
                existing = None
            break
    if existing and "</rdf:RDF>" in existing:
        # encoding宣言がUTF-8以外だと、UTF-8で追記した部分と矛盾して壊れる
        head = existing[:200].lower()
        if "encoding=" in head and "utf-8" not in head and "utf8" not in head:
            warnings.append(
                "既存XMPのencoding宣言がUTF-8でないため追記せず新規XMPにしました")
            return packet_bytes, warnings
        if not _xml_well_formed(existing.encode("utf-8")):
            warnings.append("既存XMPが整形式でないため追記せず新規XMPにしました")
            return packet_bytes, warnings
        merged = existing.replace("</rdf:RDF>", desc + "</rdf:RDF>", 1)
        merged_bytes = merged.encode("utf-8")
        if _xml_well_formed(merged_bytes):
            return merged_bytes, warnings
        warnings.append("既存XMPへ追記すると壊れるため新規XMPにしました")
    return packet_bytes, warnings


def _jxl_box(box_type: bytes, payload: bytes) -> bytes:
    total = len(payload) + 8
    if total <= 0xFFFFFFFF:
        return struct.pack(">I", total) + box_type + payload
    # 4GB超はlargesize形式 (size=1 + 64bitサイズ)
    return struct.pack(">I", 1) + box_type + struct.pack(">Q", total + 8) \
        + payload


def _scan_jxl_boxes(f, file_size: int):
    """開いたJXLコンテナのボックス一覧 [(type, offset, header_len, size)]。
    seekのみで走査する。構造が壊れていれば ValueError。"""
    boxes = []
    pos = 0
    while pos < file_size:
        if pos + 8 > file_size:
            raise ValueError("JXLコンテナ末尾に不完全なボックスヘッダがあります")
        f.seek(pos)
        head = f.read(8)
        size = struct.unpack(">I", head[:4])[0]
        box_type = head[4:8]
        header = 8
        if size == 1:
            if pos + 16 > file_size:
                raise ValueError("JXL largesizeボックスのヘッダが不完全です")
            size = struct.unpack(">Q", f.read(8))[0]
            header = 16
        elif size == 0:
            size = file_size - pos  # 末尾まで
        if size < header:
            raise ValueError(f"JXLボックス {box_type!r} のサイズが不正です")
        if pos + size > file_size:
            raise ValueError(f"JXLボックス {box_type!r} がファイル末尾を超えています")
        boxes.append((box_type, pos, header, size))
        pos += size
    return boxes


def _text_uuid_payload(text_chunks) -> bytes:
    """テキストチャンク原文を保存するuuidボックスのペイロードを作る。"""
    import base64
    return _TEXT_UUID + _TEXT_MAGIC + zlib.compress(json.dumps(
        [[ctype, base64.b64encode(data).decode("ascii")]
         for ctype, data in text_chunks]).encode("ascii"), 9)


def _decode_text_uuid_payload(payload: bytes):
    """当ツールのテキスト原文uuidペイロードなら [(type, data), ...]、
    別のuuidなら None。内容が破損していれば ValueError。"""
    import base64
    if payload[:16] != _TEXT_UUID or \
            payload[16:16 + len(_TEXT_MAGIC)] != _TEXT_MAGIC:
        return None
    try:
        raw = _zlib_decompress_capped(
            payload[16 + len(_TEXT_MAGIC):],
            _MAX_METADATA_DECOMPRESSED)
        return [(ctype, base64.b64decode(b64, validate=True))
                for ctype, b64 in json.loads(raw)]
    except Exception as e:
        raise ValueError(
            f"テキスト原文uuidボックスが破損しています: {e}") from e


def append_jxl_boxes(jxl_path: Path, boxes):
    """JXLコンテナ末尾にボックス群 [(type, payload), ...] を追加する。
    裸コーデストリームならコンテナで包んでから追加する。
    末尾ボックスが size=0 (末尾まで) の場合は実サイズに書き換えてから
    追記する (追記分がそのボックスに吸収されて読めなくなるのを防ぐ)。"""
    if not boxes:
        return
    file_size = jxl_path.stat().st_size
    with open(jxl_path, "r+b") as f:
        magic = f.read(2)
        if magic == b"\xff\x0a":  # 裸コーデストリーム -> コンテナ化
            # 一時ファイルへストリームコピーしてから原子的に置き換える
            # 一時ファイル名は元の名前を含めない (長名・MAX_PATH対策)
            tmp_fd, tmp_name = tempfile.mkstemp(
                prefix=".jxlconv-", suffix=".tmp",
                dir=str(jxl_path.parent))
            try:
                with os.fdopen(tmp_fd, "wb") as out:
                    out.write(_jxl_box(b"JXL ", b"\r\n\x87\n"))
                    out.write(_jxl_box(b"ftyp", b"jxl \x00\x00\x00\x00jxl "))
                    # jxlcボックス (4GB超はlargesize)
                    if file_size + 8 <= 0xFFFFFFFF:
                        out.write(struct.pack(">I", file_size + 8) + b"jxlc")
                    else:
                        out.write(struct.pack(">I", 1) + b"jxlc"
                                  + struct.pack(">Q", file_size + 16))
                    f.seek(0)
                    shutil.copyfileobj(f, out, 1 << 20)
                    for box_type, payload in boxes:
                        out.write(_jxl_box(box_type, payload))
                f.close()
                try:
                    shutil.copymode(jxl_path, tmp_name)
                except OSError:
                    pass
                _replace_with_retry(tmp_name, jxl_path,
                                    attempts=3, delay=0.2)
            except BaseException:
                try:
                    os.unlink(tmp_name)
                except OSError:
                    pass
                raise
            return
        scanned = _scan_jxl_boxes(f, file_size)
        if scanned:
            _box_type, offset, _header, size = scanned[-1]
            f.seek(offset)
            raw_size = struct.unpack(">I", f.read(4))[0]
            if raw_size == 0:
                # size=0 のまま追記すると追記分が吸収される。実サイズへ書き換える
                if size > 0xFFFFFFFF:
                    raise ValueError("末尾ボックスが大きすぎてサイズを書き換えられません")
                f.seek(offset)
                f.write(struct.pack(">I", size))
        f.seek(0, os.SEEK_END)
        for box_type, payload in boxes:
            f.write(_jxl_box(box_type, payload))


def append_text_uuid_box(jxl_path: Path, text_chunks):
    """JXLコンテナ末尾にテキストチャンク原文のuuidボックスを追加する。"""
    append_jxl_boxes(jxl_path, [(b"uuid", _text_uuid_payload(text_chunks))])


def scan_jxl_container(jxl_path: Path):
    """(裸コーデストリームか, [(type, offset, header_len, size), ...])。
    構造が壊れていれば ValueError。ペイロードは読まない。"""
    file_size = jxl_path.stat().st_size
    with open(jxl_path, "rb") as f:
        if f.read(2) == b"\xff\x0a":
            return True, []
        return False, _scan_jxl_boxes(f, file_size)


def _read_jxl_box_payload(jxl_path: Path, box) -> bytes:
    _box_type, offset, header, size = box
    with open(jxl_path, "rb") as f:
        f.seek(offset + header)
        payload = f.read(size - header)
    if len(payload) != size - header:
        raise ValueError("JXLボックスを読み切れませんでした")
    return payload


def read_all_text_uuid_chunks(jxl_path: Path):
    """当ツールのテキスト原文uuidボックス全件のチャンクを連結して返す。
    無ければ空リスト。破損していれば ValueError。"""
    bare, boxes = scan_jxl_container(jxl_path)
    if bare:
        return []
    chunks = []
    for box in boxes:
        if box[0] != b"uuid":
            continue
        decoded = _decode_text_uuid_payload(
            _read_jxl_box_payload(jxl_path, box))
        if decoded is not None:
            chunks.extend(decoded)
    return chunks


def read_text_uuid_box(jxl_path: Path):
    """uuidボックスから [(type, data), ...] を復元する。無ければ None。
    コンテナ構造やuuid内容が破損していれば ValueError。seekで必要部分だけ読む。"""
    bare, boxes = scan_jxl_container(jxl_path)
    if bare:
        return None
    for box in boxes:
        if box[0] != b"uuid":
            continue
        decoded = _decode_text_uuid_payload(
            _read_jxl_box_payload(jxl_path, box))
        if decoded is not None:
            return decoded
    return None


# メタデータ系として読み出すボックス種別。標準の Exif (大文字E) と
# libjxl旧来の exif (小文字) の両方、圧縮ボックス brob、JUMBF jumb を含む。
_JXL_METADATA_BOX_TYPES = (b"iccp", b"Exif", b"exif", b"xml ", b"uuid",
                           b"brob", b"jumb")


def read_jxl_metadata_boxes(jxl_path: Path):
    """JXLコンテナ内のメタデータ系ボックス {type: [payload, ...]} を返す。
    裸コーデストリームなら空dict。構造破損は ValueError。"""
    result = {}
    bare, boxes = scan_jxl_container(jxl_path)
    if bare:
        return result
    for box in boxes:
        if box[0] in _JXL_METADATA_BOX_TYPES:
            result.setdefault(box[0], []).append(
                _read_jxl_box_payload(jxl_path, box))
    return result


def exif_box_tiff(payload: bytes) -> bytes:
    """Exif/exifボックスのペイロードからTIFF本体を取り出す。
    先頭4バイトがTIFFヘッダへのオフセットの形式と、TIFF直書きの
    両方に対応する。"""
    if payload[:2] in (b"II", b"MM"):
        return payload
    if len(payload) > 4:
        offset = struct.unpack(">I", payload[:4])[0]
        if 4 + offset < len(payload):
            return payload[4 + offset:]
    return payload


# 構造ボックス (メタデータではないので引き継ぎ判定の対象外)
_JXL_STRUCTURAL_BOXES = {b"JXL ", b"ftyp", b"jxlc", b"jxlp", b"jbrd"}


def classify_jxl_grayscale_boxes(jxl_path: Path):
    """JXL→JXLグレースケール化に向けコンテナボックスを分類する。返り値 dict:
      bare: 裸コーデストリームか
      has_jbrd: JPEG復元データ入りか
      carry: バイト列のまま新JXLへ引き継ぐ [(type, payload), ...]
             (Exif/exif・xml・テキスト原文uuid・Exif/xml入りbrob)
      iccp_boxes: ICCボックス [(type, payload), ...] (iccp / iccp入りbrob)。
             カラーかGRAYかは呼び出し側がプロファイルで判定する
      discard: 破棄してよいもの (パディング等) の説明リスト
      unknown: 判別できないメタデータの説明リスト
             (未知ボックス/uuid、jumb、判別不能なbrob等)
      exif_tiffs / xml_payloads / text_chunks: 引き継ぎ済み内容の照合用
    構造破損は ValueError。"""
    result = {"bare": False, "has_jbrd": False, "carry": [],
              "iccp_boxes": [], "discard": [], "unknown": [],
              "exif_tiffs": [], "xml_payloads": [], "text_chunks": []}
    bare, boxes = scan_jxl_container(jxl_path)
    result["bare"] = bare
    if bare:
        return result
    for box in boxes:
        box_type = box[0]
        if box_type in _JXL_STRUCTURAL_BOXES:
            if box_type == b"jbrd":
                result["has_jbrd"] = True
            continue
        if box_type in (b"free", b"skip"):
            result["discard"].append(
                f"{box_type.decode('ascii')}ボックス (パディング)")
            continue
        if box_type == b"jxll":
            result["discard"].append(
                "jxllボックス (レベル表示。新JXLのレベルは再生成される)")
            continue
        if box_type == b"jumb":
            # 内容は判別できない。巨大でも本体は読まない
            result["unknown"].append(
                f"jumbボックス (JUMBFメタデータ、内容を判別できない, "
                f"{box[3] - box[2]} bytes)")
            continue
        if box_type == b"brob":
            # 内包種別 (先頭4バイト) だけ先に読んで判定する
            with open(jxl_path, "rb") as f:
                f.seek(box[1] + box[2])
                inner = f.read(4)
            if len(inner) < 4:
                result["unknown"].append("壊れたbrobボックス (短すぎる)")
                continue
            if inner not in (b"Exif", b"exif", b"xml ", b"iccp"):
                result["unknown"].append(
                    f"判別できないbrobボックス (内包種別 {inner!r}, "
                    f"{box[3] - box[2]} bytes)")
                continue
        elif box_type not in (b"Exif", b"exif", b"xml ", b"iccp",
                              b"uuid"):
            result["unknown"].append(
                f"未知のJXLボックス {box_type!r} ({box[3] - box[2]} bytes)")
            continue
        payload = _read_jxl_box_payload(jxl_path, box)
        if box_type in (b"Exif", b"exif"):
            result["carry"].append((box_type, payload))
            result["exif_tiffs"].append(exif_box_tiff(payload))
        elif box_type == b"xml ":
            result["carry"].append((box_type, payload))
            result["xml_payloads"].append(payload)
        elif box_type == b"iccp":
            result["iccp_boxes"].append((box_type, payload))
        elif box_type == b"uuid":
            try:
                decoded = _decode_text_uuid_payload(payload)
            except ValueError as e:
                result["unknown"].append(str(e))
                continue
            if decoded is None:
                result["unknown"].append(
                    f"未知のuuidボックス (uuid={payload[:16].hex()}, "
                    f"{len(payload)} bytes)")
            else:
                result["carry"].append((box_type, payload))
                result["text_chunks"].extend(decoded)
        elif box_type == b"brob":
            # Brotli圧縮ボックス。中身は展開できないが、内包種別が
            # Exif/xml/iccp と分かればボックスごとバイト列のまま扱える
            inner = payload[:4]
            if inner in (b"Exif", b"exif", b"xml "):
                result["carry"].append((box_type, payload))
                # 中身の照合はできないため exif_tiffs/xml_payloads には
                # 入れない (ref.png側の同内容は別途引き継ぎ対象になる)
            elif inner == b"iccp":
                result["iccp_boxes"].append((box_type, payload))
    return result


def jxl_missing_carry_boxes(jxl_path: Path, expected):
    """引き継いだはずのボックス群 [(type, payload), ...] が出力JXLに
    バイト列一致で存在するか確認し、見つからないものの説明を返す。"""
    if not expected:
        return []
    from collections import Counter
    wanted = Counter(expected)
    bare, boxes = scan_jxl_container(jxl_path)
    if bare:
        return [f"{t!r}ボックス" for t, _p in expected]
    found = Counter()
    wanted_types = {t for t, _p in expected}
    for box in boxes:
        if box[0] in wanted_types:
            found[(box[0], _read_jxl_box_payload(jxl_path, box))] += 1
    missing = []
    for (box_type, _payload), count in wanted.items():
        if found[(box_type, _payload)] < count:
            missing.append(f"{box_type!r}ボックスの引き継ぎを確認できない")
    return missing


def jxl_has_iccp_box(jxl_path: Path) -> bool:
    """出力JXLに iccp (またはiccp入りbrob) ボックスがあるか。"""
    try:
        bare, boxes = scan_jxl_container(jxl_path)
    except Exception:
        return False
    if bare:
        return False
    for box in boxes:
        if box[0] == b"iccp":
            return True
        if box[0] == b"brob":
            try:
                if _read_jxl_box_payload(jxl_path, box)[:4] == b"iccp":
                    return True
            except Exception:
                pass
    return False


def _copy_file_range(src_f, out_f, start: int, end: int):
    """開いたファイルの [start, end) を out_f へストリームコピーする。"""
    src_f.seek(start)
    remaining = end - start
    while remaining > 0:
        piece = src_f.read(min(1 << 20, remaining))
        if not piece:
            raise PngError("PNGを読み切れませんでした")
        out_f.write(piece)
        remaining -= len(piece)


def restore_png_text_chunks(png_path: Path, text_chunks):
    """PNGへテキストチャンクを原文のまま挿入する (IHDR直後)。
    既存のXMP iTXt (djxlが書いたもの) は原文側と重複するので除く。
    一時ファイル+os.replace で原子的に置き換え、挿入できなければ例外
    (元のPNGは無傷のまま)。ファイル全体はメモリに読まず、
    チャンク単位でストリームコピーする。"""
    png_path = Path(png_path)
    for ctype_s, _cdata in text_chunks:
        if len(ctype_s) != 4 or not ctype_s.isascii() or not ctype_s.isalpha():
            raise PngError(f"不正なチャンク種別: {ctype_s!r}")
    has_xmp = any(is_xmp_chunk(c) for c in text_chunks)
    file_size = png_path.stat().st_size
    tmp_fd, tmp_name = tempfile.mkstemp(
        prefix=".jxlconv-", suffix=".tmp", dir=str(png_path.parent))
    try:
        inserted = False
        with open(png_path, "rb") as src_f, \
                os.fdopen(tmp_fd, "wb") as out_f:
            if src_f.read(8) != b"\x89PNG\r\n\x1a\n":
                raise PngError("PNGではありません")
            out_f.write(b"\x89PNG\r\n\x1a\n")
            pos = 8
            while pos + 8 <= file_size:
                src_f.seek(pos)
                head = src_f.read(8)
                length = struct.unpack(">I", head[:4])[0]
                ctype = head[4:8]
                if pos + 12 + length > file_size:
                    raise PngError(
                        f"PNGチャンク {ctype!r} の長さが"
                        "ファイル末尾を超えています")
                skip = False
                if has_xmp and ctype == b"iTXt":
                    peek = src_f.read(min(length, 64))
                    skip = peek.split(b"\x00", 1)[0] == \
                        b"XML:com.adobe.xmp"
                if not skip:
                    _copy_file_range(src_f, out_f, pos, pos + 12 + length)
                pos += 12 + length
                if ctype == b"IHDR" and not inserted:
                    for ctype_s, cdata in text_chunks:
                        out_f.write(_png_chunk(
                            ctype_s.encode("ascii"), cdata))
                    inserted = True
                if ctype == b"IEND":
                    break
            if not inserted:
                raise PngError(
                    "IHDRが見つからずテキストチャンクを挿入できませんでした")
            # 末尾の余分なデータ (IEND以降) も保持する
            if pos < file_size:
                _copy_file_range(src_f, out_f, pos, file_size)
        try:
            shutil.copymode(png_path, tmp_name)
        except OSError:
            pass
        _replace_with_retry(tmp_name, png_path, attempts=3, delay=0.2)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise



# ---------------------------------------------------------------------------
# メタデータ引き継ぎの検証
# ---------------------------------------------------------------------------
# cjxl/libjxlがどのメタデータをどう引き継ぐかはバージョン依存で未確定な部分が
# あるため、「引き継がれたことを確認できたもの」だけを合格とし、確認できない
# 場合はJXLは配置しても元ファイルを削除しない (呼び出し側が判断する)。

_PNG_META_CHUNKS = (b"iCCP", b"sRGB", b"gAMA", b"cHRM", b"eXIf", b"pHYs")
# sRGBチャンクが意味する gAMA / cHRM の標準値
_SRGB_GAMA = 45455
_SRGB_CHRM = (31270, 32900, 64000, 33000, 30000, 60000, 15000, 6000)


def read_png_metadata(path: Path):
    """PNGの色・解像度・EXIF系チャンクを読む。
    {"icc": [profile bytes], "srgb": [bytes], "gama": [int],
     "chrm": [tuple], "exif": [bytes], "phys": [bytes], "errors": [str]}"""
    meta = {"icc": [], "srgb": [], "gama": [], "chrm": [], "exif": [],
            "phys": [], "errors": []}
    try:
        file_size = path.stat().st_size
        with open(path, "rb") as f:
            if f.read(8) != b"\x89PNG\r\n\x1a\n":
                meta["errors"].append("PNGシグネチャ不正")
                return meta
            pos = 8
            while pos + 8 <= file_size:
                f.seek(pos)
                head = f.read(8)
                length = struct.unpack(">I", head[:4])[0]
                ctype = head[4:8]
                if pos + 12 + length > file_size:
                    meta["errors"].append(
                        f"PNGチャンク {ctype!r} の長さがファイル末尾を超えています")
                    break
                if ctype in _PNG_META_CHUNKS:
                    body = f.read(length)
                    try:
                        if ctype == b"iCCP":
                            _name, rest = body.split(b"\x00", 1)
                            if not rest or rest[0] != 0:
                                raise ValueError("iCCP圧縮方式が不正")
                            meta["icc"].append(_zlib_decompress_capped(
                                rest[1:], _MAX_METADATA_DECOMPRESSED))
                        elif ctype == b"sRGB":
                            meta["srgb"].append(body)
                        elif ctype == b"gAMA" and len(body) == 4:
                            meta["gama"].append(struct.unpack(">I", body)[0])
                        elif ctype == b"cHRM" and len(body) == 32:
                            meta["chrm"].append(struct.unpack(">8I", body))
                        elif ctype == b"eXIf":
                            meta["exif"].append(body)
                        elif ctype == b"pHYs":
                            meta["phys"].append(body)
                    except Exception as e:
                        meta["errors"].append(
                            f"{ctype.decode('ascii', 'replace')}チャンク解析失敗: {e}")
                pos += 12 + length
                if ctype == b"IEND":
                    break
    except OSError as e:
        meta["errors"].append(f"メタデータ読み取りエラー: {e}")
    return meta


# ---- PNGチャンクのグレースケール化メタデータ分類 ----

# 既知だがグレースケール化では引き継げないチャンク (未知扱い:
# 既定で置き換え中止、破棄オプションONなら破棄して進める)
_PNG_UNCARRYABLE_CHUNKS = {
    b"sBIT": "sBITチャンク (チャンネル別有効ビット数)",
    b"pCAL": "pCALチャンク (ピクセル値の校正情報)",
    b"sTER": "sTERチャンク (ステレオ画像情報)",
    b"dSIG": "dSIGチャンク (デジタル署名、書き換えで無効になる)",
    b"acTL": "acTLチャンク (アニメーションPNG)",
    b"fcTL": "fcTLチャンク (アニメーションPNG)",
    b"fdAT": "fdATチャンク (アニメーションPNG)",
}
# PNG→PNGではバイト列のまま引き継げるが、JXLへは引き継げないチャンク
_PNG_PNG_ONLY_CARRY = {
    b"tIME": "tIMEチャンク (更新時刻)",
    b"sCAL": "sCALチャンク (物理スケール)",
    b"oFFs": "oFFsチャンク (画像位置オフセット)",
}


def scan_png_chunks(path: Path):
    """PNGの全チャンク [(type, body, crc_ok), ...] と IEND以降の
    余分なバイト列を返す。構造破損は PngError。
    IDATの本体は保持しない (body=b"") がCRCは検証する。"""
    file_size = Path(path).stat().st_size
    chunks = []
    trailing = b""
    with open(path, "rb") as f:
        if f.read(8) != b"\x89PNG\r\n\x1a\n":
            raise PngError("PNGシグネチャ不正")
        pos = 8
        while pos < file_size:
            if pos + 8 > file_size:
                raise PngError("PNGチャンクヘッダが途中で終わっています")
            f.seek(pos)
            head = f.read(8)
            length = struct.unpack(">I", head[:4])[0]
            ctype = head[4:8]
            if pos + 12 + length > file_size:
                raise PngError(
                    f"PNGチャンク {ctype!r} の長さがファイル末尾を超えています")
            crc_value = zlib.crc32(ctype)
            if ctype == b"IDAT":
                body = b""
                remaining = length
                while remaining > 0:
                    piece = f.read(min(1 << 20, remaining))
                    if not piece:
                        raise PngError("PNGチャンクを読み切れませんでした")
                    crc_value = zlib.crc32(piece, crc_value)
                    remaining -= len(piece)
            else:
                body = f.read(length)
                if len(body) != length:
                    raise PngError("PNGチャンクを読み切れませんでした")
                crc_value = zlib.crc32(body, crc_value)
            crc = struct.unpack(">I", f.read(4))[0]
            chunks.append((ctype, body,
                           (crc_value & 0xFFFFFFFF) == crc))
            pos += 12 + length
            if ctype == b"IEND":
                trailing = f.read()
                break
    return chunks, trailing


def classify_png_grayscale_metadata(path: Path, destination: str = "png"):
    """PNGをグレースケール化する際のメタデータを分類する。
    destination は "png" (同形式置き換え) か "jxl" (グレースケールJXL化)。
    返り値 dict:
      carry_chunks: バイト列のまま引き継ぐ [(type, body), ...]
        (eXIf / pHYs / 単独gAMA / テキスト / GRAY ICCのiCCP /
         destination=png のとき tIME・sCAL・oFFs)
      discard: 色だけのメタデータ等、破棄してログに明示する説明リスト
      unknown: 判別できないメタデータの説明リスト (未知チャンク、
        壊れたメタデータチャンク、判別不能ICC等)
      errors: 構造破損の説明リスト (常に置き換え中止)
      phys / gama / exif / text_chunks / icc_profiles: 照合用の抽出結果
      icc_class: None (ICCなし) / "gray" / "color" / "unknown"
    read_png_metadata の errors 相当 (iCCP解析失敗等) も unknown/errors に
    含めるため、呼び出し側はこれを見ればメタデータ破損を見落とさない。"""
    result = {"carry_chunks": [], "discard": [], "unknown": [],
              "errors": [], "phys": [], "gama": [], "exif": [],
              "text_chunks": [], "icc_profiles": [], "icc_class": None}
    try:
        chunks, trailing = scan_png_chunks(path)
    except (ValueError, OSError) as e:
        result["errors"].append(str(e))
        return result
    types = [ctype for ctype, _body, _crc in chunks]
    if not types or types[0] != b"IHDR":
        result["errors"].append("PNGの先頭チャンクがIHDRではありません")
    if types.count(b"IHDR") > 1:
        result["errors"].append("PNGにIHDRが複数あります")
    if b"IEND" not in types:
        result["errors"].append("PNGにIENDがありません")
    has_srgb = b"sRGB" in types
    has_iccp = b"iCCP" in types
    for ctype, body, crc_ok in chunks:
        name = ctype.decode("ascii", "replace")
        if not crc_ok:
            if ctype in (b"IHDR", b"PLTE", b"IDAT", b"IEND"):
                result["errors"].append(f"{name}チャンクのCRCが一致しません")
            else:
                result["unknown"].append(
                    f"{name}チャンク (CRC不一致、内容を信頼できない)")
            continue
        if ctype in (b"IHDR", b"IDAT", b"IEND", b"tRNS"):
            continue  # 構造/ピクセル側 (tRNSの透明度はピクセルへ展開済み)
        if ctype == b"PLTE":
            result["discard"].append("PLTEチャンク (カラーパレット)")
        elif ctype == b"eXIf":
            if not body:
                result["unknown"].append("空のeXIfチャンク")
            else:
                result["carry_chunks"].append((ctype, body))
                result["exif"].append(body)
        elif ctype == b"pHYs":
            if len(body) != 9 or body[8] not in (0, 1):
                result["unknown"].append(
                    f"壊れたpHYsチャンク ({len(body)} bytes)")
            else:
                result["carry_chunks"].append((ctype, body))
                result["phys"].append(body)
        elif ctype in (b"tEXt", b"zTXt", b"iTXt"):
            if b"\x00" not in body:
                result["unknown"].append(f"壊れた{name}チャンク (キーワードなし)")
            else:
                result["carry_chunks"].append((ctype, body))
                result["text_chunks"].append((name, body))
        elif ctype == b"gAMA":
            if len(body) != 4:
                result["unknown"].append(
                    f"壊れたgAMAチャンク ({len(body)} bytes)")
            elif has_srgb or has_iccp:
                # sRGB/ICCが正であり gAMAは近似フォールバック。
                # グレースケール側に残すと解釈が変わるため破棄する
                result["discard"].append(
                    "gAMAチャンク (sRGB/ICCのフォールバック値)")
            else:
                # 単独のガンマはグレースケールでも意味が残る
                result["carry_chunks"].append((ctype, body))
                result["gama"].append(struct.unpack(">I", body)[0])
        elif ctype == b"sRGB":
            if len(body) != 1:
                result["unknown"].append(
                    f"壊れたsRGBチャンク ({len(body)} bytes)")
            else:
                result["discard"].append("sRGBチャンク (色空間宣言)")
        elif ctype == b"cHRM":
            if len(body) != 32:
                result["unknown"].append(
                    f"壊れたcHRMチャンク ({len(body)} bytes)")
            else:
                result["discard"].append("cHRMチャンク (色度座標)")
        elif ctype == b"iCCP":
            try:
                _pname, rest = body.split(b"\x00", 1)
                if not rest or rest[0] != 0:
                    raise ValueError("iCCP圧縮方式が不正")
                profile = _zlib_decompress_capped(
                    rest[1:], _MAX_METADATA_DECOMPRESSED)
            except Exception as e:
                result["unknown"].append(f"iCCPチャンク解析失敗: {e}")
                if result["icc_class"] is None:
                    result["icc_class"] = "unknown"
                continue
            result["icc_profiles"].append(profile)
            space = icc_profile_color_space(profile)
            if space == b"GRAY":
                result["carry_chunks"].append((ctype, body))
                if result["icc_class"] is None:
                    result["icc_class"] = "gray"
            elif space is not None:
                result["discard"].append(
                    f"カラーICCプロファイル (iCCP、色空間 "
                    f"{space.decode('ascii', 'replace')})")
                if result["icc_class"] is None:
                    result["icc_class"] = "color"
            else:
                result["unknown"].append(
                    "判別できないICCプロファイル (iCCP)")
                result["icc_class"] = "unknown"
        elif ctype == b"bKGD":
            if len(body) not in (1, 2, 6):
                result["unknown"].append(
                    f"壊れたbKGDチャンク ({len(body)} bytes)")
            else:
                result["discard"].append("bKGDチャンク (背景色)")
        elif ctype == b"hIST":
            result["discard"].append("hISTチャンク (パレット使用頻度)")
        elif ctype == b"sPLT":
            result["discard"].append("sPLTチャンク (推奨パレット)")
        elif ctype in _PNG_PNG_ONLY_CARRY:
            if destination == "png":
                result["carry_chunks"].append((ctype, body))
            else:
                result["unknown"].append(
                    _PNG_PNG_ONLY_CARRY[ctype] + " (JXLへ引き継げない)")
        elif ctype in _PNG_UNCARRYABLE_CHUNKS:
            result["unknown"].append(_PNG_UNCARRYABLE_CHUNKS[ctype])
        else:
            result["unknown"].append(
                f"未知のPNGチャンク {ctype!r} ({len(body)} bytes)")
    if trailing:
        result["unknown"].append(
            f"PNG末尾 (IEND以降) の余分なデータ {len(trailing)} bytes")
    return result


def _insert_png_raw_chunks(path: Path, raw_chunks):
    """原文チャンク列 (長さ+種別+本体+CRC) をIHDR直後へ挿入する。
    ファイル全体は読まずストリームコピーし、一時ファイル経由で
    原子的に置き換える (失敗時は元のファイルが無傷)。"""
    path = Path(path)
    file_size = path.stat().st_size
    with open(path, "rb") as f:
        head = f.read(8 + 8 + 13 + 4)
    if len(head) < 33 or head[:8] != b"\x89PNG\r\n\x1a\n" \
            or head[12:16] != b"IHDR":
        raise PngError("PNGではありません")
    ihdr_len = struct.unpack(">I", head[8:12])[0]
    if ihdr_len != 13:
        raise PngError(f"PNG IHDRの長さが不正 ({ihdr_len} bytes)")
    insert_at = 8 + 12 + ihdr_len
    if insert_at > file_size:
        raise PngError("PNG IHDRがファイル末尾を超えている")
    tmp_fd, tmp_name = tempfile.mkstemp(
        prefix=".jxlconv-", suffix=".tmp", dir=str(path.parent))
    try:
        with open(path, "rb") as src_f, os.fdopen(tmp_fd, "wb") as out_f:
            _copy_file_range(src_f, out_f, 0, insert_at)
            for raw in raw_chunks:
                out_f.write(raw)
            _copy_file_range(src_f, out_f, insert_at, file_size)
        try:
            shutil.copymode(path, tmp_name)
        except OSError:
            pass
        _replace_with_retry(tmp_name, path, attempts=3, delay=0.2)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def insert_png_chunks(path: Path, chunks):
    """PNGのIHDR直後にチャンク群 [(type, body), ...] を原文のまま挿入する。
    中間ファイル/一時ファイル用だが、置き換え自体も原子的に行う。"""
    if not chunks:
        return
    _insert_png_raw_chunks(
        path, [_png_chunk(ctype, body) for ctype, body in chunks])



def png_missing_carry_chunks(path: Path, expected):
    """引き継いだはずのチャンク群がPNGにバイト列一致で存在するか確認し、
    見つからないものの説明を返す。pHYsもここで検証される。"""
    if not expected:
        return []
    from collections import Counter
    try:
        chunks, _trailing = scan_png_chunks(path)
    except Exception as e:
        return [f"出力PNGを解析できない: {e}"]
    found = Counter((ctype, body) for ctype, body, _crc in chunks)
    missing = []
    for (ctype, body), count in Counter(expected).items():
        if found[(ctype, body)] < count:
            missing.append(
                f"{ctype.decode('ascii', 'replace')}チャンクの"
                "引き継ぎを確認できない")
    return missing


def _xmp_pngtext_entries(xml_payloads):
    """xmlボックス群から移植テキスト (keyword, text) の集合を抽出する。
    1つも整形式でなければ None。"""
    import xml.etree.ElementTree as ET
    entries = set()
    parsed_any = False
    for payload in xml_payloads:
        try:
            root = ET.fromstring(payload)
        except Exception:
            continue
        parsed_any = True
        for li in root.iter():
            if not li.tag.endswith("}li") and li.tag != "li":
                continue
            kw = text = None
            for child in li:
                if child.tag.endswith("}Keyword"):
                    kw = child.text or ""
                elif child.tag.endswith("}Text"):
                    text = child.text or ""
            if kw is not None:
                entries.add((kw, text or ""))
    return entries if parsed_any else None


def _icc_confirmed(expected_profiles, jxl_boxes, djxl_meta):
    """ICCプロファイルの引き継ぎが確認できるか。
    djxl出力PNGのiCCPがあればプロファイル一致を要求する。無ければ
    iccpボックスの存在をもって引き継ぎとみなす (iccpボックス内は
    Brotli圧縮で標準ライブラリでは展開できないため)。"""
    if not expected_profiles:
        return True
    if djxl_meta and djxl_meta["icc"]:
        return sorted(djxl_meta["icc"]) == sorted(expected_profiles)
    return bool(jxl_boxes.get(b"iccp"))


def _exif_confirmed(expected_list, jxl_boxes, djxl_meta):
    if not expected_list:
        return True
    if djxl_meta and djxl_meta["exif"]:
        return sorted(djxl_meta["exif"]) == sorted(expected_list)
    # 標準の Exif (大文字E) と libjxl旧来の exif (小文字) の両方を見る
    payloads = jxl_boxes.get(b"Exif", []) + jxl_boxes.get(b"exif", [])
    for expected in expected_list:
        # Exifボックスは先頭4バイトがTIFFヘッダへのオフセットの場合がある
        if not any(p == expected or exif_box_tiff(p) == expected
                   or p.endswith(expected) for p in payloads):
            return False
    return True


_PNG_EXTRA_META_CHUNKS = (b"tIME", b"sCAL", b"oFFs", b"bKGD", b"hIST",
                          b"sPLT", b"sBIT", b"pCAL", b"sTER")


def png_extra_meta_chunks(path: Path):
    """EXIF変換・uuid原文保存の対象になるPNG補助チャンクを返す。"""
    try:
        chunks, _trailing = scan_png_chunks(path)
    except Exception:
        return []
    return [(ctype.decode("ascii"), body)
            for ctype, body, crc_ok in chunks
            if crc_ok and ctype in _PNG_EXTRA_META_CHUNKS]


def extra_meta_exif_tiff(phys, extra_chunks, user_comment=None):
    """pHYs/tIME/oFFs/sCAL からEXIFタグ群のTIFFを作る。
    変換できるものが無ければ None。"""
    from fractions import Fraction
    tags = []  # (tag, type, count, value_bytes_or_rational)

    def dpi_frac(ppm):
        frac = Fraction(ppm * 254, 10000)
        nearest = round(frac)
        if nearest > 0 and abs(frac - nearest) < Fraction(1, 100):
            return Fraction(nearest, 1)
        return frac

    res = None
    if phys and len(phys) == 9:
        x_ppm, y_ppm, unit = struct.unpack(">IIB", phys)
        if unit == 1 and x_ppm and y_ppm:
            res = (dpi_frac(x_ppm), dpi_frac(y_ppm))
    for ctype, body in extra_chunks:
        if ctype == "sCAL" and res is None and len(body) > 2:
            # unit 1=メートル, 2=ラジアン。幅/高さは1ピクセルの物理量
            try:
                unit = body[0]
                w_s, h_s = body[1:].split(b"\x00", 1)
                w, h = float(w_s), float(h_s)
                if unit == 1 and w > 0 and h > 0:
                    res = (dpi_frac(round(1.0 / w)),
                           dpi_frac(round(1.0 / h)))
            except Exception:
                pass
        elif ctype == "tIME" and len(body) == 7:
            year, mon, day, hh, mm, ss = struct.unpack(">HBBBBB", body)
            text = (f"{year:04d}:{mon:02d}:{day:02d} "
                    f"{hh:02d}:{mm:02d}:{ss:02d}\x00").encode("ascii")
            if len(text) == 20:
                tags.append((306, 2, 20, text))
        elif ctype == "oFFs" and len(body) == 9:
            x_off, y_off, unit = struct.unpack(">iiB", body)
            if unit == 0 and x_off >= 0 and y_off >= 0:
                # ピクセル単位・非負のみEXIF位置タグへ (RATIONALは符号なし)
                tags.append((286, 5, 1, Fraction(x_off, 1)))
                tags.append((287, 5, 1, Fraction(y_off, 1)))
    if res:
        tags.append((282, 5, 1, res[0]))
        tags.append((283, 5, 1, res[1]))
        tags.append((296, 3, 1, 2))
    if user_comment:
        # Exif IFDへのポインタ (34665) をIFD0へ追加する
        tags.append((34665, 4, 1, None))
    if not tags:
        return None
    tags.sort(key=lambda t: t[0])
    header = b"II" + struct.pack("<H", 42) + struct.pack("<I", 8)
    data_offset = 8 + 2 + len(tags) * 12 + 4
    entries = b""
    data = b""
    for tag, typ, count, value in tags:
        entries += struct.pack("<HHI", tag, typ, count)
        if typ == 5:
            entries += struct.pack("<I", data_offset + len(data))
            data += struct.pack("<II", value.numerator,
                                value.denominator)
        elif typ == 2:
            entries += struct.pack("<I", data_offset + len(data))
            data += value
            if len(data) % 2:
                data += b"\x00"
        elif typ == 3:
            entries += struct.pack("<H", value) + b"\x00\x00"
        elif typ == 4 and value is None:
            # Exif IFDポインタ: データ末尾のExif IFD位置を指す
            exif_ifd_offset = data_offset + len(data) + (
                len(user_comment) + (len(user_comment) % 2)
                if user_comment else 0)
            entries += struct.pack("<I", exif_ifd_offset)
    ifd = struct.pack("<H", len(tags)) + entries + struct.pack("<I", 0)
    if user_comment:
        # UserComment本体 (UNICODE\0 + UTF-16BE) をデータ末尾へ置き、
        # その後にExif IFD (37510 UserComment) を置く
        comment_offset = data_offset + len(data)
        data += user_comment
        if len(data) % 2:
            data += b"\x00"
        exif_entry = struct.pack("<HHI", 37510, 7, len(user_comment))
        exif_entry += struct.pack("<I", comment_offset)
        data += struct.pack("<H", 1) + exif_entry + struct.pack("<I", 0)
    return header + ifd + data


def phys_exif_tiff(phys: bytes):
    """PNG pHYs (9バイト) から解像度タグだけのTIFFを作る。
    unit=1 (ピクセル/メートル) のときだけ。unit=0 (縦横比のみ) は
    EXIFに表せないため None。"""
    if len(phys) != 9:
        return None
    x_ppm, y_ppm, unit = struct.unpack(">IIB", phys)
    if unit != 1 or x_ppm == 0 or y_ppm == 0:
        return None
    from fractions import Fraction
    def _dpi(ppm):
        frac = Fraction(ppm * 254, 10000)
        # 300dpi等の整数DPIは丸め誤差を吸収して整数で表す
        nearest = round(frac)
        if nearest > 0 and abs(frac - nearest) < Fraction(1, 100):
            return Fraction(nearest, 1)
        return frac
    x_dpi = _dpi(x_ppm)
    y_dpi = _dpi(y_ppm)
    # TIFF (little endian), IFD0: 282/283 RATIONAL, 296 SHORT=2 (inch)
    header = b"II" + struct.pack("<H", 42) + struct.pack("<I", 8)
    entries = b""
    data = b""
    data_offset = 8 + 2 + 3 * 12 + 4
    for tag, frac in ((282, x_dpi), (283, y_dpi)):
        entries += struct.pack("<HHI", tag, 5, 1)
        entries += struct.pack("<I", data_offset + len(data))
        data += struct.pack("<II", frac.numerator, frac.denominator)
    entries += struct.pack("<HHI", 296, 3, 1)
    entries += struct.pack("<H", 2) + b"\x00\x00"
    ifd = struct.pack("<H", 3) + entries + struct.pack("<I", 0)
    return header + ifd + data


def _phys_confirmed(src_phys, jxl_boxes, djxl_meta):
    """pHYs引き継ぎ確認: djxl出力PNGに同値があるか、uuid原文保存に
    pHYsチャンクがあるか、EXIF解像度タグが一致すれば確認済み。"""
    if djxl_meta and djxl_meta["phys"] == src_phys:
        return True
    for payload in jxl_boxes.get(b"uuid", []):
        try:
            decoded = _decode_text_uuid_payload(payload)
        except ValueError:
            continue
        if decoded and [d for t, d in decoded
                        if t == "pHYs"] == src_phys:
            return True
    return False


def verify_png_metadata(src_meta, text_chunks, transplant, jxl_path,
                        verify_png):
    """PNG→JXLのメタデータ引き継ぎを確認し、確認できない項目の説明リストを返す。
    空リストなら全て確認できた (=元ファイルを削除してよい)。"""
    problems = list(src_meta["errors"])
    try:
        jxl_boxes = read_jxl_metadata_boxes(jxl_path)
    except Exception as e:
        return problems + [f"JXLコンテナを解析できない: {e}"]
    djxl_meta = read_png_metadata(verify_png) if verify_png else None

    icc_ok = _icc_confirmed(src_meta["icc"], jxl_boxes, djxl_meta)
    if src_meta["icc"] and not icc_ok:
        problems.append("ICCプロファイル (iCCP) の引き継ぎを確認できない")
    if not _exif_confirmed(src_meta["exif"], jxl_boxes, djxl_meta):
        problems.append("EXIF (eXIf) の引き継ぎを確認できない")

    # 色系チャンク: ICCが確認できればそれが正であり、sRGB/gAMA/cHRMは
    # フォールバック情報なので個別確認は不要とする。
    if not (src_meta["icc"] and icc_ok):
        srgb_ok = bool(src_meta["srgb"]) and djxl_meta is not None \
            and djxl_meta["srgb"] == src_meta["srgb"]
        if src_meta["srgb"] and not srgb_ok:
            problems.append("sRGBチャンクの引き継ぎを確認できない")
        if src_meta["gama"]:
            gama = src_meta["gama"][0]
            djxl_gama = djxl_meta["gama"][0] if djxl_meta and djxl_meta["gama"] else None
            close = djxl_gama is not None and \
                abs(djxl_gama - gama) <= max(1000, gama // 100)
            # sRGBチャンクが両方にあり gAMAがsRGB標準値なら意味的に引き継ぎ済み
            srgb_implied = srgb_ok and abs(gama - _SRGB_GAMA) <= 1000
            if not close and not srgb_implied:
                problems.append("gAMAチャンクの引き継ぎを確認できない")
        if src_meta["chrm"]:
            chrm = src_meta["chrm"][0]
            djxl_chrm = djxl_meta["chrm"][0] if djxl_meta and djxl_meta["chrm"] else None
            close = djxl_chrm is not None and all(
                abs(a - b) <= 500 for a, b in zip(djxl_chrm, chrm))
            srgb_implied = srgb_ok and all(
                abs(a - b) <= 500 for a, b in zip(chrm, _SRGB_CHRM))
            if not close and not srgb_implied:
                problems.append("cHRMチャンクの引き継ぎを確認できない")
    if src_meta["phys"]:
        if not _phys_confirmed(src_meta["phys"], jxl_boxes, djxl_meta):
            problems.append("pHYs (解像度) の引き継ぎを確認できない")

    # テキスト移植: XMP側に移植エントリが入っているか。
    # (原文そのものはuuidボックスの読み戻しで別途確認する)
    expected_entries = set()
    for ctype, data in transplant:
        keyword, text, err = parse_text_chunk_ex(ctype, data)
        if not err:
            expected_entries.add((keyword, text))
    xml_payloads = jxl_boxes.get(b"xml ", [])
    if expected_entries:
        entries = _xmp_pngtext_entries(xml_payloads)
        if entries is None or not expected_entries.issubset(entries):
            problems.append("テキストメタデータのXMP移植を確認できない")
    elif any(is_xmp_chunk(c) for c in text_chunks):
        # 既存XMPのみの場合: xmlボックスがあり整形式なら引き継ぎとみなす
        # (原文はuuidボックスにも保存される)
        if not xml_payloads or not any(_xml_well_formed(p)
                                        for p in xml_payloads):
            problems.append("既存XMPの引き継ぎを確認できない")
    return problems


def verify_webp_metadata(expected, jxl_path, verify_png):
    """WebP→JXLのICC/EXIF/XMP引き継ぎを確認する。
    expected は {"icc": bytes|None, "exif": ..., "xmp": ...}。
    確認できない項目の説明リストを返す。"""
    problems = []
    try:
        jxl_boxes = read_jxl_metadata_boxes(jxl_path)
    except Exception as e:
        return [f"JXLコンテナを解析できない: {e}"]
    djxl_meta = read_png_metadata(verify_png) if verify_png else None
    if expected.get("icc"):
        if not _icc_confirmed([expected["icc"]], jxl_boxes, djxl_meta):
            problems.append("ICCプロファイルの引き継ぎを確認できない")
    if expected.get("exif"):
        if not _exif_confirmed([expected["exif"]], jxl_boxes, djxl_meta):
            problems.append("EXIFの引き継ぎを確認できない")
    if expected.get("xmp"):
        payloads = jxl_boxes.get(b"xml ", [])
        ok = any(p == expected["xmp"] for p in payloads)
        if not ok and payloads:
            # バイト列が違っても、XMLとして等価なら引き継ぎとみなす
            import xml.etree.ElementTree as ET
            try:
                expected_canon = ET.canonicalize(expected["xmp"].decode("utf-8"))
                ok = any(ET.canonicalize(p.decode("utf-8")) == expected_canon
                         for p in payloads)
            except Exception:
                ok = False
        if not ok:
            problems.append("XMPの引き継ぎを確認できない")
    return problems



def write_bmp_achromatic(path: Path, img: DecodedImage):
    """グレースケール画像を無彩色BMPとして書く。
    アルファなしは24bit、gray_alphaはアルファマスク付き32bit
    (BITMAPV4HEADER) でアルファを保持する。
    (8bitパレットBMPはパレット形式になるため使わない。)
    解像度は元の bmp_ppm、無ければ phys (単位=メートル) を書き戻し、
    どちらも無ければ未指定 (0, 0) とする (72dpiを勝手に付けない)。
    physがBMPで表せない形 (単位なし・範囲外) なら書かずに例外。"""
    if img.bitdepth != 8:
        # 16bitは上位8bitへ落とすと劣化するので書かない
        raise ImageDecodeError("16bit画像のBMP書き出しは劣化するため不可")
    if len(img.bmp_ppm) == 2:
        xppm, yppm = img.bmp_ppm
    elif img.phys:
        if len(img.phys) != 9:
            raise ImageDecodeError("解像度 (pHYs) の形式が不正でBMPに書けない")
        px, py, unit = struct.unpack(">IIB", img.phys)
        if unit != 1 or px > 0x7FFFFFFF or py > 0x7FFFFFFF:
            raise ImageDecodeError(
                "解像度 (pHYs) をBMPの解像度として表せない")
        xppm, yppm = px, py
    else:
        xppm, yppm = 0, 0
    if img.mode == "gray_alpha":
        body = bytearray()
        for row in reversed(img.rows):  # bottom-up, BGRA
            line = bytearray(img.width * 4)
            gray, alpha = row[0::2], row[1::2]
            line[0::4] = gray
            line[1::4] = gray
            line[2::4] = gray
            line[3::4] = alpha
            body += line
        # BITMAPV4HEADER (108): RGBAマスク + sRGB。解像度欄はV3以前と同位置
        dib = struct.pack("<IiiHHIIiiII", 108, img.width, img.height,
                          1, 32, 3, len(body), xppm, yppm, 0, 0)
        dib += struct.pack("<IIII", 0x00FF0000, 0x0000FF00,
                           0x000000FF, 0xFF000000)
        dib += struct.pack("<I", 0x73524742)  # LCS_sRGB
        dib += b"\x00" * (108 - len(dib))  # endpoints/gammaは未使用
        header = b"BM" + struct.pack(
            "<IHHI", 14 + len(dib) + len(body), 0, 0, 14 + len(dib)) + dib
        Path(path).write_bytes(header + bytes(body))
        return
    row_bytes = (img.width * 3 + 3) & ~3
    body = bytearray()
    for row in reversed(img.rows):  # bottom-up, BGR
        line = bytearray(row_bytes)
        line[0:img.width * 3:3] = row
        line[1:img.width * 3:3] = row
        line[2:img.width * 3:3] = row
        body += line
    header = b"BM" + struct.pack("<IHHI", 54 + len(body), 0, 0, 54)
    header += struct.pack("<IiiHH", 40, img.width, img.height, 1, 24)
    header += struct.pack("<IIiiII", 0, len(body), xppm, yppm, 0, 0)
    Path(path).write_bytes(header + bytes(body))


def write_tga_gray(path: Path, img: DecodedImage):
    """グレースケールTGA (type 3、8bit / gray+alpha 16bit) を書く。"""
    if img.bitdepth != 8:
        raise ImageDecodeError("16bit画像のTGA書き出しは劣化するため不可")
    bpp = 16 if img.mode == "gray_alpha" else 8
    header = struct.pack("<BBBHHBHHHHBB", 0, 0, 3, 0, 0, 0, 0, 0,
                         img.width, img.height, bpp,
                         8 if bpp == 16 else 0)
    # 原点は左下 (descriptor bit5=0) なので行を逆順に書く
    body = b"".join(reversed(img.rows))
    Path(path).write_bytes(header + body)


def write_pnm_gray(path: Path, img: DecodedImage, pam: bool):
    """グレースケールPNMを書く。pam=TrueならPAM、それ以外はPGM (P5)。"""
    maxval = _sample_max(img.bitdepth)
    if pam:
        tupl = "GRAYSCALE_ALPHA" if img.mode == "gray_alpha" \
            else "GRAYSCALE"
        depth = 2 if img.mode == "gray_alpha" else 1
        header = (f"P7\nWIDTH {img.width}\nHEIGHT {img.height}\n"
                  f"DEPTH {depth}\nMAXVAL {maxval}\n"
                  f"TUPLTYPE {tupl}\nENDHDR\n").encode("ascii")
    else:
        if img.mode == "gray_alpha":
            raise ImageDecodeError("アルファ付きはPGMに書けない")
        header = f"P5\n{img.width} {img.height}\n{maxval}\n".encode()
    Path(path).write_bytes(header + b"".join(img.rows))


def write_qoi_achromatic(path: Path, img: DecodedImage):
    """無彩色QOIを書く (QOIにグレースケール形式は無いためRGBで保持)。"""
    if img.bitdepth != 8:
        raise ImageDecodeError("16bit画像のQOI書き出しは劣化するため不可")
    channels = 4 if img.mode == "gray_alpha" else 3
    out = bytearray(b"qoif" + struct.pack(">II", img.width, img.height)
                    + bytes([channels, 0]))
    prev = None
    run = 0

    def flush_run():
        nonlocal run
        while run > 0:
            n = min(run, 62)
            out.append(0xC0 | (n - 1))
            run -= n

    # 行バイト列を直接走査する (全ピクセルのタプル列を作らない)
    if channels == 4:
        pixel_iter = ((row[i], row[i + 1])
                      for row in img.rows
                      for i in range(0, img.width * 2, 2))
    else:
        pixel_iter = ((value, 255) for row in img.rows for value in row)
    for gray, alpha in pixel_iter:
        rgba = (gray, gray, gray, alpha)
        if rgba == prev:
            run += 1
            continue
        flush_run()
        if channels == 4 and (prev is None or rgba[3] != prev[3]):
            out.append(0xFF)
            out += bytes(rgba)
        else:
            out.append(0xFE)
            out += bytes(rgba[:3])
        prev = rgba
    flush_run()
    out += b"\x00" * 7 + b"\x01"
    Path(path).write_bytes(bytes(out))


def _copy_png_meta_chunks(src: Path, dst: Path):
    """src PNGの色・解像度・EXIF系チャンク (原文) を dst PNGのIHDR直後へ
    複写する。パレット展開した中間PNGに元のメタデータを載せ直すため。
    読めない場合は何もしない (検証側で引き継ぎ不可として原本保持になる)。
    src全体は読まず、対象チャンクだけをseek読みする。"""
    try:
        file_size = Path(src).stat().st_size
        raw_chunks = []
        with open(src, "rb") as f:
            if f.read(8) != b"\x89PNG\r\n\x1a\n":
                return
            pos = 8
            while pos + 8 <= file_size:
                f.seek(pos)
                head = f.read(8)
                length = struct.unpack(">I", head[:4])[0]
                ctype = head[4:8]
                if pos + 12 + length > file_size:
                    return
                if ctype in _PNG_META_CHUNKS:
                    f.seek(pos)
                    raw = f.read(12 + length)
                    if len(raw) != 12 + length:
                        return
                    raw_chunks.append(raw)
                pos += 12 + length
                if ctype == b"IEND":
                    break
        if raw_chunks:
            _insert_png_raw_chunks(dst, raw_chunks)
    except (OSError, PngError):
        return



# ---------------------------------------------------------------------------
# アーカイブをフォルダ扱いで変換し、再圧縮する。
# 読み込みは7-Zipが展開できる形式全般、再圧縮はzip/7zのみ
# ---------------------------------------------------------------------------

ARCHIVE_EXTS = {
    ".zip", ".7z", ".cbz", ".cb7",
    # 7-Zipが展開できる形式 (再圧縮はzip/7zへ変換される)
    ".rar", ".cbr", ".tar", ".tgz", ".tbz2", ".txz",
    ".gz", ".bz2", ".xz", ".lzma", ".z",
    ".lzh", ".cab", ".arj", ".cpio", ".xar",
    # iso/msi/vhd等のシステムイメージ・インストーラ系は対象外
    # (中身の画像を変換してzip化し元を消すと破壊になるため)
}
_ARCHIVE_MAX_DEPTH = 5


def _is_archive_path(path) -> bool:
    return Path(path).suffix.lower() in ARCHIVE_EXTS


def _archive_magic_ok(path: Path) -> bool:
    try:
        with open(path, "rb") as f:
            head = f.read(6)
    except OSError:
        return False
    ext = path.suffix.lower()
    if ext in (".zip", ".cbz"):
        return head[:4] in (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")
    if ext in (".7z", ".cb7"):
        return head == b"7z\xbc\xaf\x27\x1c"
    # その他の形式は7z.exeの展開可否で判定する
    return True


_JUNK_NAMES = {"thumbs.db", ".ds_store", "desktop.ini"}


def _is_junk_rel(rel: str) -> bool:
    parts = rel.split("/")
    if "__MACOSX" in parts:
        return True
    return parts[-1].lower() in _JUNK_NAMES


def _cleanup_extract_dir(extract_dir: Path):
    """展開フォルダからゴミファイルと空フォルダを取り除く。
    除去した件数を返す。"""
    removed = 0
    for dirpath, dirnames, filenames in os.walk(
            extract_dir, topdown=False):
        for fn in filenames:
            p = Path(dirpath) / fn
            rel = p.relative_to(extract_dir).as_posix()
            if _is_junk_rel(rel):
                try:
                    p.unlink()
                    removed += 1
                except OSError:
                    pass
        for dn in dirnames:
            p = Path(dirpath) / dn
            rel = p.relative_to(extract_dir).as_posix()
            if _is_junk_rel(rel) or not any(p.iterdir()):
                try:
                    shutil.rmtree(p) if _is_junk_rel(rel) else p.rmdir()
                    removed += 1
                except OSError:
                    pass
    return removed


def _flatten_top_folder(extract_dir: Path):
    """中身がフォルダ1つだけなら、その中身を直下へ移す。
    移したフォルダ名 (無ければ None) を返す。"""
    children = list(extract_dir.iterdir())
    if len(children) != 1 or not children[0].is_dir():
        return None
    top = children[0]
    for child in list(top.iterdir()):
        child.rename(extract_dir / child.name)
    top.rmdir()
    return top.name


def _copy_file_times(stat_result, dest: Path):
    """元ファイルの日時 (作成/アクセス/更新) を dest へコピーする。
    stat_result は os.stat_result か (ctime_ns, atime_ns, mtime_ns)。
    作成日時はWindowsでのみ SetFileTime で設定する。"""
    # os.stat_result も tuple のサブクラスなので型を厳密に見る
    if type(stat_result) is tuple:
        ctime_ns, atime_ns, mtime_ns = stat_result
    else:
        ctime_ns = stat_result.st_ctime_ns
        atime_ns = stat_result.st_atime_ns
        mtime_ns = stat_result.st_mtime_ns
    try:
        os.utime(dest, ns=(atime_ns, mtime_ns))
    except OSError:
        pass
    if sys.platform != "win32":
        return
    try:
        import ctypes
        from ctypes import wintypes

        class FILETIME(ctypes.Structure):
            _fields_ = [("dwLowDateTime", wintypes.DWORD),
                        ("dwHighDateTime", wintypes.DWORD)]

        def to_filetime(unix_ns):
            ticks = unix_ns // 100 + 116444736000000000
            return FILETIME(ticks & 0xFFFFFFFF, (ticks >> 32) & 0xFFFFFFFF)

        kernel32 = ctypes.windll.kernel32
        kernel32.CreateFileW.restype = wintypes.HANDLE
        kernel32.CreateFileW.argtypes = [
            wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
            ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD,
            wintypes.HANDLE]
        kernel32.SetFileTime.restype = wintypes.BOOL
        kernel32.SetFileTime.argtypes = [
            wintypes.HANDLE, ctypes.POINTER(FILETIME),
            ctypes.POINTER(FILETIME), ctypes.POINTER(FILETIME)]
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        handle = kernel32.CreateFileW(
            str(dest), 0x0100, 0x00000007, None, 3, 0x02000000, None)
        # FILE_WRITE_ATTRIBUTES / share all / OPEN_EXISTING / BACKUP_SEMANTICS
        if handle and handle != wintypes.HANDLE(-1).value:
            try:
                kernel32.SetFileTime(
                    handle,
                    ctypes.byref(to_filetime(ctime_ns)),
                    ctypes.byref(to_filetime(atime_ns)),
                    ctypes.byref(to_filetime(mtime_ns)))
            finally:
                kernel32.CloseHandle(handle)
    except Exception:
        pass


def _zip_entry_name(info) -> str:
    """zip内ファイル名を復号する。UTF-8フラグ無しの非ASCII名は
    cp932 (日本語zip) として読み直す。"""
    name = info.filename
    if info.flag_bits & 0x800:
        return name
    try:
        raw = name.encode("cp437")
    except UnicodeEncodeError:
        return name
    if all(b < 0x80 for b in raw):
        return name
    # UTF-8フラグ無しでも実体がUTF-8のzipがある。両方で読める場合は
    # 日本語らしい文字 (かな・漢字) が多い方を選ぶ。cp932名が偶然
    # UTF-8としても読める場合の誤判定と、その逆の両方を減らすため
    candidates = []
    for enc in ("utf-8", "cp932"):
        try:
            candidates.append(raw.decode(enc))
        except UnicodeDecodeError:
            pass
    if candidates:
        def _jp_score(text):
            score = 0
            for ch in text:
                o = ord(ch)
                if 0x3040 <= o <= 0x30FF or 0x4E00 <= o <= 0x9FFF \
                        or 0xFF66 <= o <= 0xFF9D:
                    score += 2
                elif o < 0x80:
                    score += 0
                else:
                    score -= 1
            return score
        return max(candidates, key=_jp_score)
    try:
        return raw.decode("cp932")
    except UnicodeDecodeError:
        return name


def _zip_extra_without_zip64(extra: bytes) -> bytes:
    """extraフィールドからZip64 (0x0001) を除く (サイズが変わるため)。
    NTFSタイムスタンプ (0x000a) 等はそのまま保持する。"""
    out = bytearray()
    pos = 0
    while pos + 4 <= len(extra):
        tag, size = struct.unpack("<HH", extra[pos:pos + 4])
        if pos + 4 + size > len(extra):
            break
        if tag != 0x0001:
            out += extra[pos:pos + 4 + size]
        pos += 4 + size
    return bytes(out)


def _zip_ntfs_times(extra: bytes):
    """NTFS extra (0x000a) から (mtime, atime, ctime) のUnix秒を返す。"""
    pos = 0
    while pos + 4 <= len(extra):
        tag, size = struct.unpack("<HH", extra[pos:pos + 4])
        body = extra[pos + 4:pos + 4 + size]
        if tag == 0x000A and len(body) >= 4:
            sub = 4  # reserved
            while sub + 4 <= len(body):
                stag, ssize = struct.unpack("<HH", body[sub:sub + 4])
                sbody = body[sub + 4:sub + 4 + ssize]
                if stag == 1 and len(sbody) >= 24:
                    ticks = struct.unpack("<QQQ", sbody[:24])
                    return tuple(
                        (t - 116444736000000000) / 10_000_000
                        if t else None for t in ticks)
                sub += 4 + ssize
        pos += 4 + size
    return None


def _safe_archive_relpath(name: str):
    """アーカイブ内パスを検証し、相対Posixパスを返す。危険なら None。"""
    name = name.replace("\\", "/")
    if not name or name.startswith("/") or ":" in name.split("/")[0]:
        return None
    parts = [p for p in name.split("/") if p not in ("", ".")]
    if any(p == ".." for p in parts):
        return None
    return "/".join(parts)


def _extract_zip(archive: Path, dest_dir: Path):
    """zipを展開し、元のエントリ情報リストを返す。問題があれば例外。"""
    import zipfile
    entries = []
    seen = set()
    with zipfile.ZipFile(archive) as zf:
        comment = zf.comment
        for info in zf.infolist():
            name = _zip_entry_name(info)
            is_dir = name.endswith("/") or info.is_dir()
            rel = _safe_archive_relpath(name.rstrip("/"))
            if rel is None or rel == "":
                if is_dir and name.strip("/") in ("", "."):
                    continue
                raise ValueError(f"危険なパスを含むため中止: {name!r}")
            # Windowsでは大文字小文字違いも同一ファイルになるため
            # casefoldで重複を検知する (展開時の上書き防止)
            if rel.casefold() in seen:
                raise ValueError(f"同名エントリが重複しているため中止: {rel}")
            seen.add(rel.casefold())
            if info.flag_bits & 0x1:
                raise ValueError("パスワード付きzipのため中止")
            mode = (info.external_attr >> 16) & 0o170000
            if mode == 0o120000:
                raise ValueError(f"シンボリックリンクを含むため中止: {rel}")
            entries.append({
                "rel": rel, "is_dir": is_dir,
                "date_time": info.date_time,
                "extra": _zip_extra_without_zip64(info.extra),
                "external_attr": info.external_attr,
                "create_system": info.create_system,
                "compress_type": info.compress_type,
                "comment": info.comment,
                "ntfs_times": _zip_ntfs_times(info.extra),
            })
            target = dest_dir / rel
            if is_dir:
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info) as src_f, open(target, "wb") as out_f:
                    shutil.copyfileobj(src_f, out_f, 1024 * 1024)
    # 日時を復元する (ファイル先、フォルダ後)
    import datetime
    for entry in entries:
        if entry["is_dir"]:
            continue
        target = dest_dir / entry["rel"]
        times = entry["ntfs_times"]
        if times and times[0]:
            mtime = times[0]
            atime = times[1] or mtime
        else:
            mtime = datetime.datetime(
                *entry["date_time"]).timestamp()
            atime = mtime
        try:
            os.utime(target, (atime, mtime))
        except OSError:
            pass
    for entry in reversed(entries):
        if not entry["is_dir"]:
            continue
        target = dest_dir / entry["rel"]
        times = entry["ntfs_times"]
        if times and times[0]:
            mtime, atime = times[0], times[1] or times[0]
        else:
            mtime = datetime.datetime(
                *entry["date_time"]).timestamp()
            atime = mtime
        try:
            os.utime(target, (atime, mtime))
        except OSError:
            pass
    return entries, comment


def _repack_zip(dest_archive: Path, root: Path, entries, comment,
                changed_map, store=False, status=None, label=""):
    """展開フォルダをzipへ再圧縮する。元の順序・日時・属性を保持し、
    変換されたファイルは元のエントリ位置に .jxl として入る。"""
    import zipfile
    import datetime
    written = set()
    files = {}
    _zip_start = time.monotonic()
    _zip_done = [0]
    _zip_total = [0]
    _zip_last = [None]
    for dirpath, _dirnames, filenames in os.walk(root):
        for fn in filenames:
            p = Path(dirpath) / fn
            files[p.relative_to(root).as_posix()] = p

    def write_entry(zf, rel, entry=None, is_dir=False):
        p = files.get(rel)
        if entry is not None:
            info = zipfile.ZipInfo(rel + ("/" if entry["is_dir"] else ""),
                                   entry["date_time"])
            info.extra = entry["extra"]
            info.external_attr = entry["external_attr"]
            info.create_system = entry["create_system"]
            info.comment = entry["comment"]
            info.compress_type = zipfile.ZIP_STORED if store else (
                entry["compress_type"]
                if entry["compress_type"] in (
                    zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED,
                    zipfile.ZIP_BZIP2, zipfile.ZIP_LZMA)
                else zipfile.ZIP_DEFLATED)
        else:
            target = (root / rel) if is_dir else p
            mtime = target.stat().st_mtime
            dt = datetime.datetime.fromtimestamp(mtime)
            dt = max(dt, datetime.datetime(1980, 1, 1))
            info = zipfile.ZipInfo(
                rel + ("/" if is_dir else ""), dt.timetuple()[:6])
            info.compress_type = (zipfile.ZIP_STORED if store
                                  else zipfile.ZIP_DEFLATED)
            info.external_attr = ((0o040755 if is_dir else 0o100644)
                                  << 16) | (0x10 if is_dir else 0)
        if status and not _zip_total[0]:
            _zip_total[0] = sum(p.stat().st_size
                                 for p in files.values()) or 1
        if is_dir or (entry is not None and entry["is_dir"]):
            zf.writestr(info, b"")
        else:
            # 巨大ファイルでもメモリに全読みしない
            with open(p, "rb") as f, \
                    zf.open(info, "w", force_zip64=True) as out_f:
                shutil.copyfileobj(f, out_f, 1024 * 1024)
        written.add(rel)
        if status and _zip_total[0]:
            _zip_done[0] += (files[rel].stat().st_size
                              if rel in files else 0)
            pct = min(100, _zip_done[0] * 100 // _zip_total[0])
            elapsed = int(time.monotonic() - _zip_start)
            text = (f"{label} {pct}% "
                    f"(経過 {elapsed // 60}:{elapsed % 60:02d})")
            if text != _zip_last[0]:
                _zip_last[0] = text
                status(text)

    with zipfile.ZipFile(dest_archive, "w", zipfile.ZIP_DEFLATED,
                         compresslevel=6) as zf:
        zf.comment = comment
        for entry in entries:
            if isinstance(entry, tuple):
                # 7z由来の (rel, is_dir)。日時は展開ファイルの日時を使う
                rel, entry_is_dir = entry
                if entry_is_dir:
                    if (root / rel).is_dir():
                        write_entry(zf, rel, None, is_dir=True)
                elif rel in files:
                    write_entry(zf, rel)
                elif rel in changed_map and changed_map[rel] in files:
                    write_entry(zf, changed_map[rel])
                    written.add(rel)
                continue
            rel = entry["rel"]
            if entry["is_dir"]:
                write_entry(zf, rel, entry)
            elif rel in files:
                write_entry(zf, rel, entry)
            elif rel in changed_map and changed_map[rel] in files:
                # 変換済み: 元エントリの日時・属性のまま .jxl 名で入れる
                new_rel = changed_map[rel]
                saved = files[new_rel]
                write_entry(zf, new_rel, entry)
                written.add(rel)
            # どちらも無い場合は元ファイル削除済みとして含めない
        for rel in sorted(files):
            if rel not in written:
                write_entry(zf, rel)
    # 読み戻し検証
    with zipfile.ZipFile(dest_archive) as zf:
        bad = zf.testzip()
        if bad is not None:
            raise ValueError(f"再圧縮zipの検証失敗: {bad}")


def physical_cpu_count():
    """物理コア数を返す。取得できない場合は None。
    Windowsは GetLogicalProcessorInformationEx、Linuxは
    /proc/cpuinfo の (physical id, core id) の組数で数える。"""
    if sys.platform == "win32":
        try:
            import ctypes
            from ctypes import wintypes
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            func = kernel32.GetLogicalProcessorInformationEx
            func.argtypes = [ctypes.c_int, ctypes.c_void_p,
                             ctypes.POINTER(wintypes.DWORD)]
            func.restype = wintypes.BOOL
            length = wintypes.DWORD(0)
            # RelationProcessorCore = 0。まず必要サイズを取得する
            func(0, None, ctypes.byref(length))
            if length.value == 0:
                return None
            buf = ctypes.create_string_buffer(length.value)
            if not func(0, buf, ctypes.byref(length)):
                return None
            count = 0
            offset = 0
            while offset + 8 <= length.value:
                relationship, size = struct.unpack_from(
                    "<II", buf.raw, offset)
                if size <= 0:
                    break
                if relationship == 0:
                    count += 1
                offset += size
            return count or None
        except Exception:
            return None
    try:
        cores = set()
        physical = core = None
        for line in Path("/proc/cpuinfo").read_text(
                encoding="utf-8", errors="replace").splitlines():
            if line.startswith("physical id"):
                physical = line.split(":", 1)[1].strip()
            elif line.startswith("core id"):
                core = line.split(":", 1)[1].strip()
            elif not line.strip():
                if physical is not None and core is not None:
                    cores.add((physical, core))
                physical = core = None
        if physical is not None and core is not None:
            cores.add((physical, core))
        return len(cores) or None
    except Exception:
        return None


_REF_EXTS = ("png", "jpg", "jpeg", "webp", "bmp", "tga", "pnm", "qoi")
_REF_RE = re.compile(
    r"(?<![\w%./\\-])"
    r"([^\s\"\'<>()\[\]{}]+?\.(?:"
    + "|".join(_REF_EXTS) + r"))"
    r"(?=$|[\s\"\'<>()\[\]{}?#])",
    re.IGNORECASE)


def _rewrite_refs_in_text(text, base_dir: Path):
    """対応する .jxl が実在する画像参照だけを .jxl に書き換える。
    (書き換えたテキスト, 件数) を返す。"""
    count = 0

    def repl(m):
        nonlocal count
        token = m.group(1)
        if "://" in token or token.lower().startswith("data:"):
            return token
        from urllib.parse import unquote
        rel = unquote(token)
        stem = rel.rsplit(".", 1)[0]
        candidate = Path(stem + ".jxl")
        if not candidate.is_absolute():
            candidate = base_dir / candidate
        try:
            exists = candidate.is_file()
        except OSError:
            exists = False
        if not exists:
            return token
        count += 1
        return token.rsplit(".", 1)[0] + ".jxl"

    return _REF_RE.sub(repl, text), count


_REF_TEXT_EXTS = {
    ".html", ".htm", ".xhtml", ".xml", ".svg",
    ".css", ".scss", ".sass", ".less",
    ".js", ".mjs", ".ts", ".jsx", ".tsx", ".vue",
    ".json", ".json5", ".yaml", ".yml", ".toml", ".ini", ".cfg",
    ".md", ".markdown", ".txt", ".text", ".csv", ".tsv",
    ".php", ".asp", ".aspx", ".jsp", ".erb", ".ejs", ".hbs",
    ".py", ".rb", ".pl", ".sh", ".bat", ".ps1",
}


def rewrite_image_refs(root: Path, recursive: bool, log):
    """root配下のテキストファイル内の画像参照をJXLへ書き換える。
    ファイルの日時 (atime/mtime) は保持する。
    (変更ファイル数, 書き換え件数) を返す。"""
    root = Path(root)
    if root.is_file():
        files = [root] if root.suffix.lower() in _REF_TEXT_EXTS else []
    elif recursive:
        files = [p for p in root.rglob("*")
                 if p.is_file()
                 and p.suffix.lower() in _REF_TEXT_EXTS]
    else:
        files = [p for p in root.glob("*")
                 if p.is_file()
                 and p.suffix.lower() in _REF_TEXT_EXTS]
    changed_files = total = 0
    for path in files:
        try:
            raw = path.read_bytes()
        except OSError as e:
            log(f"参照書き換え: 読めません {path} ({e})")
            continue
        text = None
        encoding = None
        for enc in ("utf-8", "cp932", "euc_jp"):
            try:
                decoded = raw.decode(enc)
                # 往復変換で元バイト列に戻る場合のみ採用する
                # (文字コード誤判定による破損防止)
                if decoded.encode(enc) != raw:
                    continue
                text = decoded
                encoding = enc
                break
            except (UnicodeDecodeError, UnicodeEncodeError):
                continue
        if text is None:
            continue
        new_text, n = _rewrite_refs_in_text(text, path.parent)
        if n == 0 or new_text == text:
            continue
        try:
            st = path.stat()
            path.write_bytes(new_text.encode(encoding))
            os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns))
        except OSError as e:
            log(f"参照書き換え: 書けません {path} ({e})")
            continue
        changed_files += 1
        total += n
        log(f"参照書き換え: {path} ({n}件)")
    return changed_files, total


def resolve_jobs(value) -> int:
    """並列数の設定値を実数にする。"auto" は物理コア数に余裕を
    持たせて (物理コア数-2、上限8。コア数が少ない場合は-1) 決める。
    物理コア数が取れない場合は論理CPU数で代用する。"""
    if value == "auto":
        cpu = physical_cpu_count() or os.cpu_count() or 2
        if cpu > 4:
            return max(1, min(8, cpu - 2))
        return max(1, cpu - 1)
    try:
        return max(1, min(16, int(value)))
    except (TypeError, ValueError):
        return 1


class Converter:
    def __init__(self, opts: Options, log, progress=None, status=None):
        self.opts = opts
        self._log_lock = threading.Lock()

        def _locked_log(msg):
            # 並列実行時にログ行が混線しないよう1行単位で出す
            with self._log_lock:
                log(msg)
        self.log = _locked_log    # log(str)
        self.progress = progress  # progress(done, total, current_name)
        self.status = status      # status(text) ステータス行の上書き表示
        self.cancelled = False
        self._procs = set()
        self._proc_lock = threading.Lock()
        self._archive_depth = 0
        self.jobs = resolve_jobs(getattr(opts, "jobs", 1))

    def cancel(self):
        # cancelled の設定と _proc の取得を同じロック下で行う。
        # _run 側もロック下でチェック+Popen+代入するため、
        # 「チェック後・代入前にキャンセルされて止められない」競合はない。
        with self._proc_lock:
            self.cancelled = True
            procs = list(self._procs)  # ローカル退避 (競合防止)
        for proc in procs:
            try:
                if proc.poll() is None:
                    proc.terminate()
            except Exception:
                pass

    def _limit_threads(self, args):
        """並列実行時はcjxl/djxl自体のスレッド数を絞って
        CPUの取り合いを避ける。"""
        if self.jobs > 1 and args and args[0] in (
                self.opts.cjxl, self.opts.djxl) and not any(
                str(a).startswith("--num_threads") for a in args):
            per = max(1, (os.cpu_count() or 2) // self.jobs)
            return [args[0], f"--num_threads={per}"] + list(args[1:])
        return args

    def _run(self, args):
        """外部コマンド実行。(returncode, stderr末尾) を返す。
        タイムアウト時は terminate -> kill の順で確実に止める。"""
        args = self._limit_threads(args)
        creationflags = 0
        if sys.platform == "win32":
            creationflags = subprocess.CREATE_NO_WINDOW
        # チェック・Popen・代入をロック下で原子的に行う。Popen中に
        # cancel() が来てもロック解放後に代入済みプロセスを確実に止める
        # (ロック保持はプロセス生成の間だけ)。
        with self._proc_lock:
            if self.cancelled:
                return -1, "中断されました"
            proc = subprocess.Popen(
                args, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                creationflags=creationflags)
            self._procs.add(proc)
        timeout = self.opts.subprocess_timeout
        try:
            try:
                _out, err = proc.communicate(
                    timeout=timeout if timeout and timeout > 0 else None)
            except subprocess.TimeoutExpired:
                proc.terminate()
                try:
                    _out, err = proc.communicate(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    _out, err = proc.communicate()
                return -1, (f"タイムアウト ({timeout:.0f}秒) のため"
                            f"コマンドを停止しました: {args[0]}")
            return proc.returncode, err.decode("utf-8", "replace").strip()
        finally:
            with self._proc_lock:
                self._procs.discard(proc)

    def _log_discarded_metadata(self, discarded, display_name):
        """グレースケール化で破棄する色メタデータ等をログに明示する。"""
        for desc in discarded:
            self.log(f"  グレースケール化で破棄: {desc}: {display_name}")

    def _unknown_metadata_may_discard(self, unknown, display_name):
        """未知メタデータの扱い。破棄オプションONなら破棄内容をログに
        明示して True (進めてよい)、OFFなら False (置き換え中止)。"""
        if not unknown:
            return True
        if not self.opts.discard_unknown_metadata:
            return False
        for desc in unknown:
            self.log(f"  未知メタデータを破棄します "
                     f"(破棄オプション有効): {desc}: {display_name}")
        return True

    @staticmethod
    def _unknown_metadata_abort_message(unknown):
        return ("未知のメタデータがあるため置き換えない (原本保持): "
                + "; ".join(unknown)
                + "。破棄して進める場合は「未知メタデータを破棄」"
                  "オプション (--discard-unknown-metadata) を有効にしてください")

    def _classify_png_for_gray_jxl(self, prep, src: Path,
                                   abort_on_unknown: bool):
        """PNG→グレースケールJXL化のメタデータ分類とログ・中止判定。
        進めてよければ分類結果 dict、駄目なら None (prepに理由を入れる)。
        abort_on_unknown=True なら未知/破損で変換自体を中止し、
        False (パレット展開等の通常変換) なら原本保持理由に回す。"""
        cls = classify_png_grayscale_metadata(src, destination="jxl")
        self._log_discarded_metadata(cls["discard"], src.name)
        problems = list(cls["errors"])
        if cls["unknown"] and not self._unknown_metadata_may_discard(
                cls["unknown"], src.name):
            problems.append(self._unknown_metadata_abort_message(
                cls["unknown"]))
        if problems:
            if abort_on_unknown:
                prep["decode_error"] = "; ".join(problems)
                return None
            prep["keep_reasons"].extend(problems)
        # 検証用に、引き継ぐものだけを src_meta へ残す
        prep["src_meta"] = {
            "icc": [p for p in cls["icc_profiles"]
                    if icc_profile_color_space(p) == b"GRAY"],
            "srgb": [], "gama": list(cls["gama"]), "chrm": [],
            "exif": list(cls["exif"]), "phys": list(cls["phys"]),
            "errors": []}
        return cls

    @staticmethod
    def _png_gray_carry_chunks_for_jxl(cls):
        """中間グレースケールPNGへ載せるチャンク (テキストは移植/uuid側で
        扱うため除く。eXIf/pHYs/gAMA/GRAY iCCP はcjxlへ渡す)。"""
        return [(ctype, body) for ctype, body in cls["carry_chunks"]
                if ctype not in (b"tEXt", b"zTXt", b"iTXt")]

    def _prepare_source(self, item: Item, workdir: Path):
        """effortリトライで変わらない原本側の処理を1回だけ行う。
        返り値 dict: text_chunks / transplant / xmp / src_meta /
        keep_reasons (元ファイルを削除してはいけない理由) / ref_hash等。"""
        prep = {"keep_reasons": [], "text_chunks": [], "transplant": [],
                "xmp": None, "src_meta": None, "ref_hash": None,
                "webp_expected": {}, "ref_png": None, "decode_error": None,
                "expected_grayscale": item.grayscale,
                "expected_alpha": item.has_alpha,
                "verify_problems": [],
                "gray_applied": False, "already_gray": False,
                "skip_reason": None, "gray_jpeg": None,
                "gray_ref_png": None, "meta_expected": {},
                "expanded_png": None,
                # JXL→JXLグレースケール化: バイト列で引き継ぐボックス群と、
                # カラーICCを破棄したか (出力に残っていないことの検証用)、
                # コーデストリーム内GRAY ICC (cjxlへ渡すプロファイル)、
                # pHYs/gAMAの引き継ぎ検証用期待値
                "carry_boxes": [], "jxl_iccp_discarded": False,
                "gray_icc_profile": None, "phys_expected": [],
                "gama_expected": [], "display_name": item.path.name}
        src = item.path
        if item.kind == "png":
            # 移植オフでも原文保存 (uuid) とXMP確認のためテキストは読む
            try:
                prep["text_chunks"] = read_png_text_chunks(src)
            except Exception as e:
                prep["keep_reasons"].append(f"テキストチャンク読み取り失敗: {e}")
            prep["src_meta"] = read_png_metadata(src)
            if getattr(self.opts, "transplant_phys", True):
                prep["phys_chunks"] = (
                    [("pHYs", b) for b in prep["src_meta"]["phys"]])
                prep["extra_meta_chunks"] = png_extra_meta_chunks(src)
            else:
                prep["phys_chunks"] = []
                prep["extra_meta_chunks"] = []
            if self.opts.transplant_text:
                prep["transplant"] = [c for c in prep["text_chunks"]
                                      if not is_xmp_chunk(c)
                                      and not is_raw_profile_chunk(c)]
                if prep["transplant"]:
                    xmp, warnings = build_transplant_xmp(
                        prep["transplant"], prep["text_chunks"])
                    prep["xmp"] = xmp
                    for w in warnings:
                        self.log(f"  警告: {w}: {src.name}")
                        prep["keep_reasons"].append(w)
                    if xmp is None:
                        prep["keep_reasons"].append(
                            "XMP移植ができないため元ファイルを保持します")
            elif prep["text_chunks"]:
                # 移植オフでここへ来るのはXMPのみ等のケース。原文はuuidに
                # 保存するが、XMP引き継ぎは検証側で確認する
                pass
            if self.opts.grayscale:
                if item.grayscale:
                    prep["already_gray"] = True
                else:
                    try:
                        img = grayscale_decoded(decode_png_image(
                            src, self.opts.expand_palette))
                    except Exception as e:
                        prep["decode_error"] = f"グレースケール化失敗: {e}"
                        return prep
                    # メタデータ方針: EXIF/テキスト/pHYs/単独gAMA/GRAY ICCは
                    # 引き継ぎ、色メタデータは破棄してログ、未知/破損は中止
                    cls = self._classify_png_for_gray_jxl(
                        prep, src, abort_on_unknown=True)
                    if cls is None:
                        return prep
                    img.phys = b""
                    img.icc = b""
                    gray_ref = workdir / "gray_ref.png"
                    write_intermediate_png(gray_ref, img)
                    insert_png_chunks(
                        gray_ref, self._png_gray_carry_chunks_for_jxl(cls))
                    prep["gray_ref_png"] = gray_ref
                    prep["ref_hash"] = decoded_pixel_hash(img)
                    prep["expected_grayscale"] = True
                    prep["expected_alpha"] = img.has_alpha
                    prep["gray_applied"] = True
            elif item.palette and self.opts.expand_palette:
                # パレットPNGをRGB/RGBA (無彩色ならグレースケール) へ展開し、
                # 中間PNGをcjxlへ渡す。ピクセル色は展開結果と完全一致で検証し、
                # パレット番号・色一覧表は保持されない。
                try:
                    img = decode_png_image(src, expand_palette=True)
                except Exception as e:
                    prep["decode_error"] = f"パレット展開失敗: {e}"
                    return prep
                expanded = workdir / "expanded.png"
                if img.grayscale:
                    # 無彩色パレット展開もグレースケール化と同じ方針。
                    # 未知/破損メタデータは原本保持理由に回す (変換は続行)
                    cls = self._classify_png_for_gray_jxl(
                        prep, src, abort_on_unknown=False)
                    img.phys = b""
                    img.icc = b""
                    write_intermediate_png(expanded, img)
                    if cls is not None:
                        insert_png_chunks(
                            expanded,
                            self._png_gray_carry_chunks_for_jxl(cls))
                else:
                    write_intermediate_png(expanded, img)
                    _copy_png_meta_chunks(src, expanded)
                prep["expanded_png"] = expanded
                prep["ref_hash"] = decoded_pixel_hash(img)
                prep["expected_grayscale"] = img.grayscale
                prep["expected_alpha"] = img.has_alpha
        elif item.kind in _DECODERS:
            try:
                img = _decode_kind(item.kind, src,
                                   self.opts.expand_palette)
            except Exception as e:
                prep["decode_error"] = str(e)
                return prep
            if self.opts.grayscale and not img.grayscale:
                profile = img.icc
                img = grayscale_decoded(img)
                if profile:
                    space = icc_profile_color_space(profile)
                    if space == b"GRAY":
                        img.icc = profile  # GRAY ICCは引き継ぐ
                    elif space is not None:
                        self._log_discarded_metadata(
                            [f"カラーICCプロファイル (色空間 "
                             f"{space.decode('ascii', 'replace')})"],
                            src.name)
                    elif self._unknown_metadata_may_discard(
                            ["判別できないICCプロファイル"], src.name):
                        pass
                    else:
                        prep["keep_reasons"].append(
                            self._unknown_metadata_abort_message(
                                ["判別できないICCプロファイル"]))
                prep["gray_applied"] = True
            elif self.opts.grayscale:
                prep["already_gray"] = True
            ref_png = workdir / "ref.png"
            write_intermediate_png(ref_png, img)
            prep["ref_png"] = ref_png
            prep["ref_hash"] = decoded_pixel_hash(img)
            prep["expected_grayscale"] = img.grayscale
            prep["expected_alpha"] = img.has_alpha
            prep["keep_reasons"].extend(img.keep_reasons)
            # BMPのICC/解像度は中間PNGへ載せ、PNGと同じ基準で検証する
            prep["src_meta"] = {
                "icc": [img.icc] if img.icc else [], "srgb": [],
                "gama": [], "chrm": [], "exif": [],
                "phys": [img.phys] if img.phys else [], "errors": []}
            if getattr(self.opts, "transplant_phys", True):
                prep["phys_chunks"] = (
                    [("pHYs", img.phys)] if img.phys else [])
                prep["extra_meta_chunks"] = list(
                    getattr(img, "extra_meta", []))
            else:
                prep["phys_chunks"] = []
                prep["extra_meta_chunks"] = []
        elif item.kind == "jpeg" and self.opts.grayscale:
            self._prepare_gray_jpeg(src, workdir, prep)
        elif item.kind == "webp" and self.opts.grayscale:
            self._prepare_gray_webp(item, workdir, prep)
        elif item.kind == "jxl":
            self._prepare_gray_jxl(item, workdir, prep)
        return prep

    def _jpegtran_grayscale(self, src_jpeg: Path, workdir: Path, prep):
        """jpegtran -grayscale で色成分だけ捨てたJPEGを作る (輝度無劣化)。
        -copy all でEXIF/XMP/コメントは保持するが、RGB等のカラーICCと
        カラーサムネイルは出力から取り除いてログに明示する (GRAY ICCは保持)。
        寸法・成分数・EXIF/XMP/コメントの残存を検証し、合格した場合だけ
        prep["gray_jpeg"] にパスを入れて True。"""
        if not self.opts.jpegtran:
            prep["decode_error"] = ("jpegtranが見つからないため"
                                    "JPEGをグレースケール化できない")
            return False
        display_name = prep.get("display_name") or src_jpeg.name
        try:
            src_data = Path(src_jpeg).read_bytes()
        except OSError as e:
            prep["decode_error"] = f"JPEGを読み取れない: {e}"
            return False
        src_info = parse_jpeg(src_data)
        if src_info["errors"] or src_info["components"] is None:
            prep["decode_error"] = (
                "JPEG構造を解析できないため置き換えない (原本保持): "
                + "; ".join(src_info["errors"]))
            return False
        if src_info["trailing"] and not \
                self._unknown_metadata_may_discard(
                    [f"JPEG末尾 (EOI以降) の余分なデータ "
                     f"{len(src_info['trailing'])} bytes"], display_name):
            prep["decode_error"] = self._unknown_metadata_abort_message(
                [f"JPEG末尾 (EOI以降) の余分なデータ "
                 f"{len(src_info['trailing'])} bytes"])
            return False
        gray_jpeg = workdir / "gray.jpg"
        rc, err = self._run([self.opts.jpegtran, "-grayscale",
                             "-optimize", "-copy", "all",
                             "-outfile", str(gray_jpeg), str(src_jpeg)])
        if rc != 0 or not gray_jpeg.is_file():
            prep["decode_error"] = f"jpegtran失敗: {err[-300:]}"
            return False
        out_data = gray_jpeg.read_bytes()
        stripped, discarded, unknown, errors = \
            strip_jpeg_color_metadata(
                out_data,
                discard_unknown=self.opts.discard_unknown_metadata)
        if errors:
            prep["decode_error"] = (
                "jpegtran出力を解析できないため置き換えない (原本保持): "
                + "; ".join(errors))
            return False
        if unknown:
            prep["decode_error"] = \
                self._unknown_metadata_abort_message(unknown)
            return False
        self._log_discarded_metadata(discarded, display_name)
        if discarded:
            prep.setdefault("discarded_metadata", []).extend(discarded)
        if stripped != out_data:
            gray_jpeg.write_bytes(stripped)
            out_data = stripped
        out_info = parse_jpeg(out_data)
        if out_info["components"] != 1:
            prep["decode_error"] = ("jpegtran出力がグレースケールJPEG"
                                    "になっていない")
            return False
        if (out_info["width"], out_info["height"]) != \
                (src_info["width"], src_info["height"]):
            prep["decode_error"] = (
                f"検証失敗: グレースケールJPEGの寸法が元と一致しない "
                f"({src_info['width']}x{src_info['height']} -> "
                f"{out_info['width']}x{out_info['height']})。原本保持")
            return False
        problems = jpeg_preservation_problems(src_data, out_data)
        if problems:
            prep["decode_error"] = (
                "検証失敗: " + "; ".join(problems) + "。原本保持")
            return False
        prep["gray_jpeg"] = gray_jpeg
        prep["gray_applied"] = True
        prep["expected_grayscale"] = True
        prep["expected_alpha"] = False
        return True

    def _prepare_gray_jpeg(self, src: Path, workdir: Path, prep):
        if jpeg_component_count(src) == 1:
            prep["already_gray"] = True
            return
        self._jpegtran_grayscale(src, workdir, prep)

    def _gray_from_png_file(self, ref_png: Path, workdir: Path, prep,
                            extra_png_chunks=()):
        """カラーPNGファイルを輝度グレースケール中間PNGへ変換して
        prep に記録する。既にグレースケールなら already_gray。
        extra_png_chunks (pHYs/gAMA等) は中間PNGへ載せてcjxlへ渡す。"""
        info = png_header_info(ref_png)
        if info is not None and info[3] in (0, 4):
            prep["already_gray"] = True
            prep["expected_grayscale"] = True
            prep["expected_alpha"] = info[3] == 4
            return True
        try:
            img = grayscale_decoded(decode_png_image(ref_png))
        except Exception as e:
            prep["decode_error"] = f"グレースケール化失敗: {e}"
            return False
        img.phys = b""
        img.icc = b""
        gray_ref = workdir / "gray_ref.png"
        write_intermediate_png(gray_ref, img)
        insert_png_chunks(gray_ref, list(extra_png_chunks))
        prep["gray_ref_png"] = gray_ref
        prep["ref_hash"] = decoded_pixel_hash(img)
        prep["expected_grayscale"] = True
        prep["expected_alpha"] = img.has_alpha
        prep["gray_applied"] = True
        return True

    def _prepare_gray_webp(self, item: Item, workdir: Path, prep):
        if not self.opts.dwebp:
            prep["decode_error"] = "dwebpが見つからない"
            return
        ref_png = workdir / "ref.png"
        rc, err = self._run([self.opts.dwebp, str(item.path),
                             "-o", str(ref_png)])
        if rc != 0 or not ref_png.is_file():
            prep["decode_error"] = f"dwebp失敗: {err[-300:]}"
            return
        if item.webp_meta.get("icc"):
            prep["keep_reasons"].append(
                "グレースケール化でICCプロファイルを引き継げない")
        self._gray_from_png_file(ref_png, workdir, prep)

    def _jxl_iccp_decision(self, prep, box_cls, profile, display_name):
        """iccpボックス群の扱いを決める。profile は対応するICCプロファイル
        (判別できなければ None)。引き継ぐボックスを prep["carry_boxes"] へ
        足し、破棄はログ、未知は中止判定する。進めてよければ True。"""
        iccp_boxes = box_cls["iccp_boxes"]
        if not iccp_boxes:
            return True
        space = icc_profile_color_space(profile) if profile else None
        if space == b"GRAY":
            prep["carry_boxes"].extend(iccp_boxes)
            return True
        if space is not None:
            self._log_discarded_metadata(
                [f"カラーICCプロファイル (iccpボックス、色空間 "
                 f"{space.decode('ascii', 'replace')})"], display_name)
            prep["jxl_iccp_discarded"] = True
            return True
        unknown = ["判別できないICCプロファイル (iccpボックス)"]
        if self._unknown_metadata_may_discard(unknown, display_name):
            prep["jxl_iccp_discarded"] = True
            return True
        prep["decode_error"] = self._unknown_metadata_abort_message(unknown)
        return False

    def _prepare_gray_jxl(self, item: Item, workdir: Path, prep):
        """既存JXLのグレースケール化準備。jbrdボックスがあれば
        JPEG復元データ入りとして元JPEG経由、無ければピクセルJXLとして
        PNG展開経由。既にグレースケールなら skip_reason を立てる。
        メタデータ方針: Exif/exif・xml・テキスト原文uuid・Exif/xml入り
        brob はバイト列のまま新JXLへ引き継ぎ、カラーICCは破棄してログ、
        未知ボックス/uuid・jumb・判別不能brob/ICCは既定で中止
        (破棄オプションONなら破棄してログ)。"""
        src = item.path
        if not self.opts.grayscale:
            prep["skip_reason"] = ("JXL入力はグレースケール化"
                                   "でのみ対象")
            return
        try:
            box_cls = classify_jxl_grayscale_boxes(src)
        except Exception as e:
            prep["decode_error"] = f"JXLコンテナを解析できない: {e}"
            return
        prep["carry_boxes"] = list(box_cls["carry"])
        prep["text_chunks"] = list(box_cls["text_chunks"])
        if box_cls["has_jbrd"]:
            self._prepare_gray_jxl_recon(item, workdir, prep, box_cls)
            return
        # ピクセルJXL: PNGへ展開して輝度変換
        ref_png = workdir / "ref.png"
        rc, err = self._run([self.opts.djxl, str(src), str(ref_png)])
        if rc != 0 or not ref_png.is_file():
            prep["decode_error"] = f"djxl展開失敗: {err[-300:]}"
            return
        info = png_header_info(ref_png)
        if info is not None and info[3] in (0, 4):
            prep["already_gray"] = True
            prep["skip_reason"] = "既にグレースケール"
            return
        # ref.png側のメタデータ (コーデストリーム内ICC/EXIF、色チャンク、
        # pHYs、テキスト等) も含めて分類する
        cls = classify_png_grayscale_metadata(ref_png, destination="jxl")
        if cls["errors"]:
            prep["decode_error"] = (
                "展開PNGのメタデータを解析できないため置き換えない "
                "(原本保持): " + "; ".join(cls["errors"]))
            return
        unknown = list(box_cls["unknown"]) + list(cls["unknown"])
        if unknown and not self._unknown_metadata_may_discard(
                unknown, src.name):
            prep["decode_error"] = \
                self._unknown_metadata_abort_message(unknown)
            return
        self._log_discarded_metadata(
            list(box_cls["discard"]) + list(cls["discard"]), src.name)
        # ICC: iccpボックスとコーデストリーム内 (ref.png iCCP) を合わせて判定
        profiles = cls["icc_profiles"]
        profile = profiles[0] if profiles else None
        if len({bytes(p) for p in profiles}) > 1:
            unknown = ["複数の異なるICCプロファイル (iCCP)"]
            if not self._unknown_metadata_may_discard(unknown, src.name):
                prep["decode_error"] = \
                    self._unknown_metadata_abort_message(unknown)
                return
            profile = None
            prep["jxl_iccp_discarded"] = True
        elif profile is not None and not box_cls["iccp_boxes"]:
            space = icc_profile_color_space(profile)
            if space == b"GRAY":
                # コーデストリーム内GRAY ICCはcjxlへ渡して引き継ぐ
                prep["gray_icc_profile"] = profile
                prep["meta_expected"]["icc"] = profile
            elif space is not None:
                self._log_discarded_metadata(
                    [f"カラーICCプロファイル (コーデストリーム内、色空間 "
                     f"{space.decode('ascii', 'replace')})"], src.name)
                prep["jxl_iccp_discarded"] = True
            else:
                unknown = ["判別できないICCプロファイル (コーデストリーム内)"]
                if not self._unknown_metadata_may_discard(
                        unknown, src.name):
                    prep["decode_error"] = \
                        self._unknown_metadata_abort_message(unknown)
                    return
                prep["jxl_iccp_discarded"] = True
        if box_cls["iccp_boxes"] and not self._jxl_iccp_decision(
                prep, box_cls, profile, src.name):
            return
        # ref.pngのeXIfがExifボックスに無い場合はExifボックスとして引き継ぐ
        for exif_body in cls["exif"]:
            if exif_body not in box_cls["exif_tiffs"]:
                prep["carry_boxes"].append(
                    (b"Exif", struct.pack(">I", 0) + exif_body))
        # ref.pngのテキストがxml/uuidボックスに無い場合は引き継ぐ
        extra_text = []
        for chunk in cls["text_chunks"]:
            if chunk in box_cls["text_chunks"]:
                continue
            if is_xmp_chunk(chunk):
                _kw, xmp_text, xmp_err = parse_text_chunk_ex(*chunk)
                if not xmp_err and \
                        xmp_text.encode("utf-8") in box_cls["xml_payloads"]:
                    continue
                if not xmp_err:
                    prep["carry_boxes"].append(
                        (b"xml ", xmp_text.encode("utf-8")))
                    continue
            extra_text.append(chunk)
        if extra_text:
            prep["carry_boxes"].append(
                (b"uuid", _text_uuid_payload(extra_text)))
            prep["text_chunks"].extend(extra_text)
        # pHYs / 単独gAMA は中間PNGへ載せてcjxlへ渡し、出力で検証する
        prep["phys_expected"] = list(cls["phys"])
        prep["gama_expected"] = list(cls["gama"])
        extra_chunks = [(ctype, body) for ctype, body in cls["carry_chunks"]
                        if ctype in (b"pHYs", b"gAMA")]
        if not self._gray_from_png_file(ref_png, workdir, prep,
                                        extra_png_chunks=extra_chunks):
            return
        if prep["already_gray"]:
            prep["skip_reason"] = "既にグレースケール"

    def _prepare_gray_jxl_recon(self, item: Item, workdir: Path, prep,
                                box_cls):
        """JPEG復元データ (jbrd) 入りJXLのグレースケール化準備。
        コンテナ側ボックスも分類し、引き継ぐものは新JXLへ付ける。"""
        src = item.path
        recon = workdir / "recon_orig.jpg"
        rc, err = self._run([self.opts.djxl, str(src), str(recon)])
        if rc != 0 or not recon.is_file() \
                or jpeg_component_count(recon) is None:
            prep["decode_error"] = ("JPEG復元データ入りJXLから"
                                    f"元JPEGを復元できない: {err[-200:]}")
            return
        if jpeg_component_count(recon) == 1:
            prep["skip_reason"] = "既にグレースケール"
            prep["already_gray"] = True
            return
        if box_cls["unknown"] and not self._unknown_metadata_may_discard(
                box_cls["unknown"], src.name):
            prep["decode_error"] = self._unknown_metadata_abort_message(
                box_cls["unknown"])
            return
        self._log_discarded_metadata(box_cls["discard"], src.name)
        # コンテナiccpの判定材料は復元JPEG内のICCプロファイル
        profile = None
        try:
            recon_info = parse_jpeg(recon.read_bytes())
            profile, icc_state = _jpeg_icc_profile(recon_info["segments"])
            if icc_state != "ok":
                profile = None
        except OSError:
            profile = None
        if not self._jxl_iccp_decision(prep, box_cls, profile, src.name):
            return
        self._jpegtran_grayscale(recon, workdir, prep)

    def _grayscale_in_place(self, item: Item):
        """グレースケール化: 同じ形式・同じファイル名で置き換える。
        一時ファイルへ書いて検証し、合格した場合だけ原子的に置き換える。
        失敗時は元ファイルを保持する。(成功したか, メッセージ)"""
        src = item.path
        workdir = Path(tempfile.mkdtemp(prefix="jxlconv_gray_"))
        tmp_out = _temp_sibling_path(src, "graypart")
        try:
            src_stat = src.stat()
            fingerprint = (src_stat.st_size, src_stat.st_mtime_ns)
            prep = {"keep_reasons": [], "gray_applied": False,
                    "already_gray": False, "skip_reason": None,
                    "decode_error": None, "gray_jpeg": None,
                    "display_name": src.name, "discarded_metadata": []}
            note = ""
            if item.kind == "jpeg":
                if jpeg_component_count(src) == 1:
                    return False, "スキップ: 既にグレースケール"
                if not self._jpegtran_grayscale(src, workdir, prep):
                    return False, prep["decode_error"]
                shutil.copyfile(prep["gray_jpeg"], tmp_out)
                src_info = jpeg_info(src)
                out_info = jpeg_info(tmp_out)
                if out_info is None or out_info[2] != 1:
                    return False, ("検証失敗: グレースケールJPEGに"
                                   "なっていない。元ファイルを保持")
                if src_info is None or out_info[:2] != src_info[:2]:
                    return False, ("検証失敗: グレースケールJPEGの寸法が"
                                   "元と一致しない。元ファイルを保持")
                note = "jpegtran、輝度無劣化、カラーには戻せません"
                if prep["discarded_metadata"]:
                    note += "、色メタデータ破棄 (ログ参照)"
            else:
                # 元画像を展開して輝度グレースケール中間を作る
                png_carry_chunks = []
                png_discarded = []
                if item.kind == "png":
                    if item.grayscale:
                        return False, "スキップ: 既にグレースケール"
                    # メタデータ方針: EXIF/テキスト/pHYs/単独gAMA/GRAY ICCは
                    # 引き継ぎ、色メタデータは破棄してログ、破損/未知は
                    # 既定で置き換え中止 (破棄オプションで未知のみ破棄可)。
                    # read_png_metadata の errors も必ず確認する。
                    meta = read_png_metadata(src)
                    cls = classify_png_grayscale_metadata(
                        src, destination="png")
                    if cls["errors"]:
                        return False, ("スキップ: PNGメタデータが破損して"
                                       "いるため置き換えない (原本保持): "
                                       + "; ".join(cls["errors"]))
                    if meta["errors"] and not \
                            self.opts.discard_unknown_metadata:
                        return False, ("スキップ: PNGメタデータ読み取り"
                                       "エラーがあるため置き換えない "
                                       "(原本保持): "
                                       + "; ".join(meta["errors"]))
                    if cls["unknown"] and not \
                            self._unknown_metadata_may_discard(
                                cls["unknown"], src.name):
                        return False, ("スキップ: " + self
                                       ._unknown_metadata_abort_message(
                                           cls["unknown"]))
                    self._log_discarded_metadata(cls["discard"], src.name)
                    png_carry_chunks = list(cls["carry_chunks"])
                    png_discarded = list(cls["discard"])
                    try:
                        img = decode_png_image(
                            src, self.opts.expand_palette)
                    except Exception as e:
                        return False, f"デコード失敗: {e}"
                elif item.kind in _DECODERS:
                    try:
                        img = _decode_kind(item.kind, src,
                                           self.opts.expand_palette)
                    except Exception as e:
                        return False, f"デコード失敗: {e}"
                    if img.grayscale and not item.palette:
                        return False, "スキップ: 既にグレースケール"
                    # パレット形式が展開結果で既に無彩色でも、同形式の
                    # グレースケール/無彩色形式へ置き換える (展開ON時のみ
                    # ここへ来る。OFFでは走査でスキップ済み)
                    if img.icc:
                        space = icc_profile_color_space(img.icc)
                        if space is not None and space != b"GRAY":
                            # カラーICCは破棄してログに明示して進める
                            self._log_discarded_metadata(
                                [f"カラーICCプロファイル (色空間 "
                                 f"{space.decode('ascii', 'replace')})"],
                                src.name)
                            png_discarded.append("カラーICCプロファイル")
                        elif space == b"GRAY":
                            return False, ("スキップ: GRAY ICCプロファイルは"
                                           "同形式書き出しで引き継げない"
                                           "ため置き換えない")
                        elif not self._unknown_metadata_may_discard(
                                ["判別できないICCプロファイル"], src.name):
                            return False, ("スキップ: " + self
                                           ._unknown_metadata_abort_message(
                                               ["判別できないICCプロファイル"]))
                    if img.keep_reasons:
                        return False, ("スキップ: 引き継げない情報がある"
                                       "ため置き換えない ("
                                       + "; ".join(img.keep_reasons) + ")")
                elif item.kind == "webp":
                    if not self.opts.dwebp:
                        return False, "dwebpが見つからない"
                    if not self.opts.cwebp:
                        return False, ("cwebpが見つからないためWebPを"
                                       "グレースケール化できない")
                    if item.webp_meta.get("icc") or \
                            item.webp_meta.get("exif") or \
                            item.webp_meta.get("xmp"):
                        return False, ("スキップ: ICC/EXIF/XMPがあり"
                                       "引き継げないため置き換えない")
                    ref_png = workdir / "ref.png"
                    rc, err = self._run([self.opts.dwebp, str(src),
                                         "-o", str(ref_png)])
                    if rc != 0 or not ref_png.is_file():
                        return False, f"dwebp失敗: {err[-300:]}"
                    try:
                        img = decode_png_image(ref_png)
                    except Exception as e:
                        return False, f"デコード失敗: {e}"
                    if img.grayscale:
                        return False, "スキップ: 既にグレースケール"
                else:
                    return False, f"未知の形式 {item.kind}"
                gray = grayscale_decoded(img)
                if item.kind == "png":
                    # 引き継ぎチャンクは原文のまま挿入するので、
                    # 中間PNG側の自動iCCP/pHYs生成は止める
                    gray.phys = b""
                    gray.icc = b""
                expected_hash = decoded_pixel_hash(gray)
                # 同形式で一時ファイルへ書く
                try:
                    if item.kind == "png":
                        write_intermediate_png(tmp_out, gray)
                        insert_png_chunks(tmp_out, png_carry_chunks)
                    elif item.kind == "bmp":
                        write_bmp_achromatic(tmp_out, gray)
                    elif item.kind == "tga":
                        write_tga_gray(tmp_out, gray)
                    elif item.kind == "pnm":
                        write_pnm_gray(
                            tmp_out, gray,
                            pam=src.suffix.lower() == ".pam")
                    elif item.kind == "qoi":
                        write_qoi_achromatic(tmp_out, gray)
                    elif item.kind == "webp":
                        gray_png = workdir / "gray.png"
                        write_intermediate_png(gray_png, gray)
                        rc, err = self._run(
                            [self.opts.cwebp, "-lossless", "-exact",
                             str(gray_png), "-o", str(tmp_out)])
                        if rc != 0 or not tmp_out.is_file():
                            return False, f"cwebp失敗: {err[-300:]}"
                except Exception as e:
                    return False, f"グレースケール書き出し失敗: {e}"
                # 検証: 書き出したファイルを読み戻してピクセル一致と
                # グレースケール/無彩色を確認する
                try:
                    if item.kind == "png":
                        info = png_header_info(tmp_out)
                        if not info or info[3] not in (0, 4):
                            return False, ("検証失敗: グレースケールPNG"
                                           "でない。元ファイルを保持")
                        src_info = png_header_info(src)
                        if src_info and info[:2] != src_info[:2]:
                            return False, ("検証失敗: グレースケールPNGの"
                                           "寸法が元と一致しない。"
                                           "元ファイルを保持")
                        # pHYs含め引き継ぎチャンクが原文のまま残っているか
                        missing = png_missing_carry_chunks(
                            tmp_out, png_carry_chunks)
                        if missing:
                            return False, ("検証失敗: " + "; ".join(missing)
                                           + "。元ファイルを保持")
                        # 破棄したはずの色メタデータが残っていないか
                        out_chunks, _trailing = scan_png_chunks(tmp_out)
                        out_types = {ctype for ctype, _b, _c in out_chunks}
                        leftover = out_types & {b"sRGB", b"cHRM", b"bKGD",
                                                b"hIST", b"sPLT", b"PLTE"}
                        if b"iCCP" in out_types and not any(
                                ctype == b"iCCP"
                                for ctype, _b in png_carry_chunks):
                            leftover.add(b"iCCP")
                        if leftover:
                            return False, (
                                "検証失敗: 破棄したはずの色メタデータ "
                                + ", ".join(sorted(
                                    t.decode("ascii", "replace")
                                    for t in leftover))
                                + " が残っている。元ファイルを保持")
                        actual_hash = png_pixel_hash(tmp_out)
                    elif item.kind == "webp":
                        verify_png = workdir / "verify.png"
                        rc, err = self._run([self.opts.dwebp, str(tmp_out),
                                             "-o", str(verify_png)])
                        if rc != 0 or not verify_png.is_file():
                            return False, f"検証失敗: dwebp {err[-200:]}"
                        actual_hash = png_pixel_hash(verify_png)
                    else:
                        back = _DECODERS[item.kind](tmp_out)
                        if not back.grayscale and item.kind not in (
                                "bmp", "qoi"):
                            return False, ("検証失敗: グレースケールで"
                                           "ない。元ファイルを保持")
                        if item.kind == "bmp" and (
                                back.bmp_ppm != gray.bmp_ppm
                                or back.phys != gray.phys):
                            return False, ("検証失敗: BMPの解像度が元と"
                                           "一致しない。元ファイルを保持")
                        actual_hash = decoded_pixel_hash(back)
                except Exception as e:
                    return False, f"検証失敗: {e}。元ファイルを保持"
                if actual_hash != expected_hash:
                    return False, ("検証失敗: 輝度ピクセルが一致しない。"
                                   "元ファイルを保持")
                note = "輝度変換、元には戻せません"
                if png_discarded:
                    note += "、色メタデータ破棄 (ログ参照)"
                if item.palette:
                    note = ("パレット展開 (パレット番号・色一覧表は"
                            "保持されません)、" + note)
            # 置き換え直前のキャンセル・変更チェック
            if self.cancelled:
                return False, "中断: 元ファイルを保持しました"
            try:
                now = src.stat()
                changed = (now.st_size, now.st_mtime_ns) != fingerprint
            except OSError:
                changed = True
            if changed:
                return False, ("置き換え中止: 元ファイルが処理中に"
                               "変更されたため保持")
            new_size = tmp_out.stat().st_size
            try:
                shutil.copymode(src, tmp_out)
            except OSError:
                pass
            _replace_with_retry(tmp_out, src, attempts=3, delay=0.2)
            try:
                os.utime(src, (src_stat.st_atime, src_stat.st_mtime))
            except OSError:
                pass
            self.log(f"  グレースケール化 ({note}): {src.name}")
            return True, (f"[グレースケール化] OK {src_stat.st_size:,} -> "
                          f"{new_size:,} bytes / 同形式で置き換え")
        except Exception as e:
            return False, f"エラー: {e}"
        finally:
            try:
                tmp_out.unlink(missing_ok=True)
            except OSError:
                pass
            shutil.rmtree(workdir, ignore_errors=True)

    def convert_one(self, item: Item):
        """(成功したか, メッセージ) を返す。
        元より大きくなったら effort を上げて再試行する (最大9)。
        高effortで失敗しても、検証済みの低effort結果があればそれを使う。"""
        if item.kind == "archive":
            return self._convert_archive(item)
        if self.opts.grayscale and item.kind != "jxl":
            # グレースケール化はJXL化せず同形式で置き換える
            return self._grayscale_in_place(item)
        src = item.path
        dst = item.output
        workdir = Path(tempfile.mkdtemp(prefix="jxlconv_"))
        efforts = [self.opts.effort] + [e for e in (7, 9)
                                        if e > self.opts.effort]
        attempt_files = []
        try:
            # TOCTOU対策: 削除直前にこの (サイズ, 更新時刻) と照合する
            src_stat = src.stat()
            src_size = src_stat.st_size
            src_fingerprint = (src_stat.st_size, src_stat.st_mtime_ns)
            prep = self._prepare_source(item, workdir)
            if prep.get("skip_reason"):
                return False, f"スキップ: {prep['skip_reason']}"
            if prep.get("decode_error"):
                return False, prep["decode_error"]
            if item.palette and self.opts.expand_palette:
                self.log(f"  パレット展開して変換します (パレット番号・"
                         f"色一覧表はJXLに保持されません): {src.name}")
            if self.opts.grayscale and prep.get("gray_applied"):
                if item.kind == "jxl" and prep.get("gray_jpeg"):
                    self.log(f"  JXL→JXLグレースケール化 (JPEG復元→"
                             f"jpegtran、輝度ビット無劣化→無劣化"
                             f"トランスコード): {src.name}")
                elif item.kind == "jxl":
                    self.log(f"  JXL→JXLグレースケール化 (PNG展開→"
                             f"輝度変換→可逆JXL。グレースケール化"
                             f"自体以外の劣化なし): {src.name}")
                else:
                    self.log(f"  グレースケール化 (輝度変換、"
                             f"元には戻せません): {src.name}")
            elif self.opts.grayscale and prep.get("already_gray"):
                self.log(f"  既にグレースケールのため通常変換: {src.name}")
            best = None  # (size, effort, path, keep_reasons)
            for effort in efforts:
                if self.cancelled:
                    return False, "中断: 元ファイルを保持しました"
                tmp_jxl = _temp_sibling_path(dst, f"part-e{effort}-")
                attempt_files.append(tmp_jxl)
                ok, msg, keep_reasons = self._convert_attempt(
                    item, effort, tmp_jxl, workdir, prep)
                if not ok:
                    if best is not None and not self.cancelled:
                        # 検証済みの結果を捨てずに使う
                        self.log(f"  警告: effort {effort} は失敗 ({msg})。"
                                 f"検証済みの effort {best[1]} の結果を"
                                 f"使います: {src.name}")
                        break
                    return False, msg
                new_size = tmp_jxl.stat().st_size
                # 同サイズなら原本保持理由の少ない (検証の通った) 試行を優先
                if best is None or (new_size, len(keep_reasons)) \
                        < (best[0], len(best[3])):
                    best = (new_size, effort, tmp_jxl, keep_reasons)
                if new_size < src_size:
                    break
                if effort != efforts[-1]:
                    self.log(f"  effort {effort} では元より大きい "
                             f"({src_size:,} -> {new_size:,} bytes)。"
                             f"effort {efforts[efforts.index(effort) + 1]} "
                             f"で再試行します: {src.name}")
            new_size, used_effort, best_path, keep_reasons = best
            if self.opts.skip_if_larger and new_size >= src_size:
                return False, (f"スキップ: effort {used_effort} まで試しても"
                               f"JXLの方が大きい "
                               f"({src_size:,} -> {new_size:,} bytes)")
            # 配置直前のキャンセル・既存チェック (無言上書き禁止)
            if self.cancelled:
                return False, "中断: JXLを配置せず元ファイルを保持しました"
            if item.kind == "jxl":
                # 既存JXLのグレースケール化: 検証合格分だけを置き換える。
                # 確認できない点 (keep_reasons) があれば置き換えない
                if keep_reasons:
                    return False, ("置き換え中止: 元のJXLを保持 ("
                                   + "; ".join(keep_reasons) + ")")
                try:
                    now = src.stat()
                    changed = (now.st_size, now.st_mtime_ns) \
                        != src_fingerprint
                except OSError:
                    changed = True
                if changed:
                    return False, ("置き換え中止: 元のJXLが変換中に"
                                   "変更されたため保持")
                try:
                    shutil.copymode(src, best_path)
                except OSError:
                    pass
                _replace_with_retry(best_path, dst, attempts=3, delay=0.2)
                try:
                    os.utime(dst, (src_stat.st_atime, src_stat.st_mtime))
                except OSError:
                    pass
                ratio = new_size * 100 // max(1, src_size)
                msg = (f"[グレースケール化] OK {src_size:,} -> "
                       f"{new_size:,} bytes ({ratio}%) / "
                       f"元のJXLを置き換え")
                if used_effort != self.opts.effort:
                    msg += f" / effort {used_effort} で再試行"
                return True, msg
            if dst.exists():
                return False, "スキップ: 同名の .jxl が既にある"
            try:
                shutil.copymode(src, best_path)
            except OSError:
                pass
            try:
                # hardlink は既存ファイルがあると失敗するので、
                # チェック後〜配置の間に作られた .jxl も上書きしない
                os.link(best_path, dst)
            except FileExistsError:
                return False, "スキップ: 同名の .jxl が既にある"
            except OSError:
                # hardlink不可のファイルシステム (exFAT等) では再確認して置換
                if dst.exists():
                    return False, "スキップ: 同名の .jxl が既にある"
                _replace_with_retry(best_path, dst, attempts=3, delay=0.2)
            # 更新日時を引き継ぐ (走査時のstatを使う)
            try:
                os.utime(dst, (src_stat.st_atime, src_stat.st_mtime))
            except OSError:
                pass
            ratio = new_size * 100 // max(1, src_size)
            prefix = "[グレースケール化] " if prep.get("gray_applied") \
                else ""
            msg = (f"{prefix}OK {src_size:,} -> {new_size:,} bytes "
                   f"({ratio}%)")
            if item.palette and self.opts.expand_palette:
                msg += " / パレット展開 (番号・色表は保持されません)"
            if used_effort != self.opts.effort:
                msg += f" / effort {used_effort} で再試行"
            if self.opts.delete_original:
                if keep_reasons:
                    msg += (" / 元ファイル保持 ("
                            + "; ".join(keep_reasons) + ")")
                elif self.cancelled:
                    msg += " / 中断のため元ファイル保持"
                else:
                    # 削除直前のTOCTOU再確認: 走査後に原本が変わっていたら消さない
                    try:
                        now = src.stat()
                        changed = (now.st_size, now.st_mtime_ns) \
                            != src_fingerprint
                    except OSError:
                        changed = True
                    dst_ok = dst.is_file() \
                        and dst.stat().st_size == new_size
                    if changed:
                        msg += (" / 元ファイルが変換中に変更されたため"
                                "削除せず保持")
                    elif not dst_ok:
                        msg += " / 配置したJXLを確認できないため元ファイル保持"
                    else:
                        try:
                            src.unlink()
                            msg += " / 元ファイル削除"
                        except OSError as e:
                            msg += f" / 元ファイル削除失敗: {e}"
            elif keep_reasons:
                msg += " / 注意: " + "; ".join(keep_reasons)
            if prep.get("transplant_notes"):
                msg += (" / メタタグ移植: "
                        + "、".join(prep["transplant_notes"]))
            return True, msg
        except Exception as e:
            return False, f"エラー: {e}"
        finally:
            for f in attempt_files:
                try:
                    f.unlink(missing_ok=True)
                except OSError:
                    pass
            shutil.rmtree(workdir, ignore_errors=True)

    def _attach_carry_boxes(self, tmp_jxl: Path, prep, keep_reasons):
        """引き継ぎボックス群を出力JXLへバイト列のまま付け、存在を検証する。
        付けられなければエラーメッセージ、付けられたが確認できなければ
        keep_reasons に理由を足して None を返す。"""
        carry = prep.get("carry_boxes") or []
        if carry:
            try:
                append_jxl_boxes(tmp_jxl, carry)
            except Exception as e:
                return f"メタデータボックス引き継ぎ失敗: {e}"
            try:
                missing = jxl_missing_carry_boxes(tmp_jxl, carry)
            except Exception as e:
                missing = [f"引き継ぎボックスを検証できない: {e}"]
            for problem in missing:
                if problem not in keep_reasons:
                    keep_reasons.append(problem)
        if prep.get("jxl_iccp_discarded") and jxl_has_iccp_box(tmp_jxl):
            problem = "破棄したはずのICCプロファイル (iccpボックス) が残っている"
            if problem not in keep_reasons:
                keep_reasons.append(problem)
        return None

    def _convert_attempt(self, item: Item, effort: int, tmp_jxl: Path,
                         workdir: Path, prep):
        """指定effortで変換+検証し tmp_jxl に置く。
        (成功したか, メッセージ, 元ファイルを保持すべき理由リスト) を返す。
        ピクセル検証に合格すれば成功とし、メタデータ等を確認できない場合は
        理由リストに入れて元ファイル削除だけを止める。"""
        # effortリトライ間で前回試行の検証問題を持ち越さない
        prep["verify_problems"] = []
        src = item.path
        keep_reasons = list(prep["keep_reasons"])
        if item.kind == "jpeg" or \
                (item.kind == "jxl" and prep.get("gray_jpeg")):
            jpeg_src = prep.get("gray_jpeg") or src
            rc, err = self._run([self.opts.cjxl, "--lossless_jpeg=1",
                                 "-e", str(effort),
                                 str(jpeg_src), str(tmp_jxl)])
            if rc != 0 or not tmp_jxl.is_file():
                return False, f"cjxl失敗: {err[-300:]}", keep_reasons
            # 検証: 元のJPEGへビット単位で復元できるか (メタデータ含め完全一致)
            recon = workdir / "recon.jpg"
            rc, err = self._run([self.opts.djxl, str(tmp_jxl), str(recon)])
            if rc != 0 or not recon.is_file():
                return False, f"djxl検証失敗: {err[-300:]}", keep_reasons
            if sha256_file(recon) != sha256_file(jpeg_src):
                return False, "検証失敗: 元のJPEGへ完全復元できない", keep_reasons
            if prep.get("gray_jpeg") and \
                    jpeg_component_count(recon) != 1:
                return False, ("検証失敗: 復元JPEGがグレースケール"
                               "でない"), keep_reasons
            if item.kind == "jxl":
                # JPEG復元データ入りJXL: コンテナ側の引き継ぎボックス
                # (Exif/xml/テキストuuid等) を新JXLへ付けて存在を検証する
                attach_error = self._attach_carry_boxes(
                    tmp_jxl, prep, keep_reasons)
                if attach_error:
                    return False, attach_error, keep_reasons
        elif item.kind == "png":
            args = [self.opts.cjxl, "-d", "0", "-e", str(effort),
                    "--keep_invisible=1"]
            text_chunks = prep["text_chunks"]
            phys_chunks = prep.get("phys_chunks", [])
            if prep["xmp"] is not None:
                xmp_file = workdir / "transplant.xmp"
                if not xmp_file.is_file():
                    xmp_file.write_bytes(prep["xmp"])
                args += ["--container=1", "-x", f"xmp={xmp_file}"]
            png_src = prep.get("gray_ref_png") \
                or prep.get("expanded_png") or src
            args += [str(png_src), str(tmp_jxl)]
            rc, err = self._run(args)
            if rc != 0 or not tmp_jxl.is_file():
                return False, f"cjxl失敗: {err[-300:]}", keep_reasons
            extra_chunks = prep.get("extra_meta_chunks", [])
            saved_chunks = text_chunks + phys_chunks + extra_chunks
            if saved_chunks:
                try:
                    append_text_uuid_box(tmp_jxl, saved_chunks)
                except Exception as e:
                    return False, f"原文保存失敗: {e}", keep_reasons
                # 読み戻し一致を確認できなければ元ファイルは消さない
                try:
                    read_back = read_text_uuid_box(tmp_jxl)
                except Exception as e:
                    read_back = None
                    keep_reasons.append(f"原文の読み戻し失敗: {e}")
                if read_back != saved_chunks:
                    keep_reasons.append(
                        "原文 (uuidボックス) の読み戻しが一致しない")
                else:
                    kinds = []
                    if text_chunks:
                        kinds.append(
                            f"テキスト{len(text_chunks)}件→XMP+原文保存")
                    meta_names = [c for c, _b in
                                  phys_chunks + extra_chunks]
                    if meta_names:
                        kinds.append(
                            "メタタグ(" + "/".join(meta_names)
                            + ")→原文保存")
                    if kinds:
                        prep.setdefault("transplant_notes", []).extend(
                            kinds)
            # pHYsをEXIF解像度タグでも移植する (既存EXIFがある場合は
            # cjxlが引き継ぐEXIFを壊さないようuuid原文保存のみ)
            # SD生成情報 (parameters) はForge Neo互換のため
            # EXIF UserCommentにも入れる
            user_comment = None
            if self.opts.transplant_text:
                for ctype, cdata in text_chunks:
                    keyword, text, err = parse_text_chunk_ex(
                        ctype, cdata)
                    if not err and keyword == "parameters" and text:
                        # tEXtはlatin-1で読まれるが実体はUTF-8のことが
                        # 多い。UTF-8として解釈できればそちらを使う
                        try:
                            text = text.encode("latin-1").decode("utf-8")
                        except (UnicodeEncodeError, UnicodeDecodeError):
                            pass
                        user_comment = (b"UNICODE\x00"
                                        + text.encode("utf-16-be"))
                        break
            if (phys_chunks or extra_chunks or user_comment) \
                    and not prep["src_meta"]["exif"]:
                tiff = extra_meta_exif_tiff(
                    phys_chunks[0][1] if phys_chunks else None,
                    extra_chunks, user_comment=user_comment)
                if tiff:
                    try:
                        append_jxl_boxes(
                            tmp_jxl,
                            [(b"Exif", struct.pack(">I", 0) + tiff)])
                        exif_kinds = []
                        if phys_chunks:
                            exif_kinds.append("pHYs→EXIF解像度")
                        extra_names = [c for c, _b in extra_chunks
                                       if c in ("tIME", "sCAL", "oFFs")]
                        if extra_names:
                            exif_kinds.append(
                                "/".join(extra_names) + "→EXIF")
                        if user_comment:
                            exif_kinds.append(
                                "parameters→EXIF UserComment")
                        if exif_kinds:
                            prep.setdefault(
                                "transplant_notes", []).extend(exif_kinds)
                    except Exception as e:
                        keep_reasons.append(
                            f"EXIF解像度タグの追加失敗: {e}")
            verify_png = self._verify_pixels(png_src, tmp_jxl, workdir,
                                             prep)
            if verify_png is None:
                return False, "検証失敗: ピクセルが一致しない", keep_reasons
            for problem in prep["verify_problems"]:
                if problem not in keep_reasons:
                    keep_reasons.append(problem)
            problems = verify_png_metadata(
                prep["src_meta"], text_chunks, prep["transplant"],
                tmp_jxl, verify_png)
            for problem in problems:
                if problem not in keep_reasons:
                    keep_reasons.append(problem)
        elif item.kind == "webp":
            if not self.opts.dwebp:
                return False, "dwebpが見つからない", keep_reasons
            ref_png = workdir / "ref.png"
            if not ref_png.is_file():
                rc, err = self._run([self.opts.dwebp, str(src),
                                     "-o", str(ref_png)])
                if rc != 0 or not ref_png.is_file():
                    return False, f"dwebp失敗: {err[-300:]}", keep_reasons
            args = [self.opts.cjxl, "-d", "0",
                    "-e", str(effort), "--keep_invisible=1"]
            # ICC/EXIF/XMP を引き継ぐ (グレースケール化時はICCを除く)
            expected = {}
            for key, hint in (("icc", "icc_pathname"), ("exif", "exif"),
                              ("xmp", "xmp")):
                if key == "icc" and prep.get("gray_ref_png"):
                    continue
                if item.webp_meta.get(key):
                    if not self.opts.webpmux:
                        return False, (f"webpmuxが無いため{key.upper()}を"
                                       f"引き継げない"), keep_reasons
                    meta_file = workdir / f"meta.{key}"
                    if not meta_file.is_file():
                        rc, err = self._run([self.opts.webpmux, "-get", key,
                                             str(src), "-o", str(meta_file)])
                        if rc != 0 or not meta_file.is_file():
                            return False, f"{key.upper()}抽出失敗: {err[-200:]}", keep_reasons
                    expected[key] = meta_file.read_bytes()
                    args += ["-x", f"{hint}={meta_file}"]
            webp_src = prep.get("gray_ref_png") or ref_png
            args += [str(webp_src), str(tmp_jxl)]
            rc, err = self._run(args)
            if rc != 0 or not tmp_jxl.is_file():
                return False, f"cjxl失敗: {err[-300:]}", keep_reasons
            # dwebp出力がグレースケールならJXLもグレースケール必須
            ref_info = png_header_info(webp_src)
            if ref_info is not None:
                prep["expected_grayscale"] = ref_info[3] in (0, 4)
                prep["expected_alpha"] = ref_info[3] in (4, 6)
            verify_png = self._verify_pixels(webp_src, tmp_jxl, workdir,
                                             prep)
            if verify_png is None:
                return False, "検証失敗: ピクセルが一致しない", keep_reasons
            for problem in prep["verify_problems"]:
                if problem not in keep_reasons:
                    keep_reasons.append(problem)
            for problem in verify_webp_metadata(expected, tmp_jxl, verify_png):
                if problem not in keep_reasons:
                    keep_reasons.append(problem)
        elif item.kind == "jxl":
            # ピクセルJXLのグレースケール化 (JPEG復元データ入りは
            # 上のjpeg分岐で処理済み)
            gray_ref = prep.get("gray_ref_png")
            if not gray_ref:
                return False, "グレースケール中間PNGがない", keep_reasons
            args = [self.opts.cjxl, "-d", "0", "-e", str(effort),
                    "--keep_invisible=1"]
            # EXIF/XMP/テキストはボックスをバイト列のまま引き継ぐため
            # cjxlの -x では渡さない。コーデストリーム内GRAY ICCだけ渡す
            if prep.get("gray_icc_profile"):
                icc_file = workdir / "jxlmeta.icc"
                if not icc_file.is_file():
                    icc_file.write_bytes(prep["gray_icc_profile"])
                args += ["-x", f"icc_pathname={icc_file}"]
            args += [str(gray_ref), str(tmp_jxl)]
            rc, err = self._run(args)
            if rc != 0 or not tmp_jxl.is_file():
                return False, f"cjxl失敗: {err[-300:]}", keep_reasons
            attach_error = self._attach_carry_boxes(
                tmp_jxl, prep, keep_reasons)
            if attach_error:
                return False, attach_error, keep_reasons
            text_chunks = prep["text_chunks"]
            if text_chunks:
                try:
                    read_back = read_all_text_uuid_chunks(tmp_jxl)
                except Exception as e:
                    read_back = None
                    keep_reasons.append(f"テキスト原文の読み戻し失敗: {e}")
                if read_back != text_chunks:
                    keep_reasons.append(
                        "テキスト原文 (uuidボックス) の読み戻しが"
                        "一致しない")
            verify_png = self._verify_pixels(gray_ref, tmp_jxl, workdir,
                                             prep)
            if verify_png is None:
                return False, "検証失敗: ピクセルが一致しない", keep_reasons
            for problem in prep["verify_problems"]:
                if problem not in keep_reasons:
                    keep_reasons.append(problem)
            for problem in verify_webp_metadata(
                    prep["meta_expected"], tmp_jxl, verify_png):
                if problem not in keep_reasons:
                    keep_reasons.append(problem)
            # pHYs / gAMA の引き継ぎ検証 (djxl出力PNGで確認)
            if prep.get("phys_expected") or prep.get("gama_expected"):
                verify_meta = read_png_metadata(verify_png)
                if prep.get("phys_expected") and \
                        verify_meta["phys"] != prep["phys_expected"]:
                    keep_reasons.append(
                        "pHYs (解像度) の引き継ぎを確認できない")
                if prep.get("gama_expected") and \
                        verify_meta["gama"] != prep["gama_expected"]:
                    keep_reasons.append(
                        "gAMAの引き継ぎを確認できない")
        elif item.kind in _DECODERS:
            if prep["decode_error"]:
                return False, f"デコード失敗: {prep['decode_error']}", \
                    keep_reasons
            ref_png = prep["ref_png"]
            args = [self.opts.cjxl, "-d", "0", "-e", str(effort),
                    "--keep_invisible=1", str(ref_png), str(tmp_jxl)]
            rc, err = self._run(args)
            if rc != 0 or not tmp_jxl.is_file():
                return False, f"cjxl失敗: {err[-300:]}", keep_reasons
            phys_chunks = prep.get("phys_chunks", [])
            extra_chunks = prep.get("extra_meta_chunks", [])
            if phys_chunks or extra_chunks:
                try:
                    append_text_uuid_box(
                        tmp_jxl, phys_chunks + extra_chunks)
                    tiff = extra_meta_exif_tiff(
                        phys_chunks[0][1] if phys_chunks else None, [])
                    if tiff:
                        append_jxl_boxes(
                            tmp_jxl,
                            [(b"Exif", struct.pack(">I", 0) + tiff)])
                    prep.setdefault("transplant_notes", []).append(
                        "解像度→EXIF+原文保存")
                except Exception as e:
                    keep_reasons.append(f"解像度移植失敗: {e}")
            verify_png = self._verify_pixels(ref_png, tmp_jxl, workdir, prep)
            if verify_png is None:
                return False, "検証失敗: ピクセルが一致しない", keep_reasons
            for problem in prep["verify_problems"]:
                if problem not in keep_reasons:
                    keep_reasons.append(problem)
            if prep["src_meta"] and (prep["src_meta"]["icc"]
                                     or prep["src_meta"]["phys"]):
                problems = verify_png_metadata(
                    prep["src_meta"], [], [], tmp_jxl, verify_png)
                for problem in problems:
                    if problem not in keep_reasons:
                        keep_reasons.append(problem)
        else:
            return False, f"未知の形式 {item.kind}", keep_reasons
        return True, "", keep_reasons

    def _verify_pixels(self, ref_png: Path, jxl: Path, workdir: Path, prep):
        """djxlで戻してピクセル一致を確認する。合格なら検証用PNGのパス、
        不合格なら None。原本側ハッシュは prep にキャッシュする。
        verify_problems はこの検証分だけを入れる (前回試行分を残さない)。"""
        prep["verify_problems"] = []
        verify_png = workdir / "verify.png"
        verify_png.unlink(missing_ok=True)
        rc, _err = self._run([self.opts.djxl, str(jxl), str(verify_png)])
        if rc != 0 or not verify_png.is_file():
            return None
        try:
            if prep["ref_hash"] is None:
                prep["ref_hash"] = png_pixel_hash(ref_png)
            if prep["ref_hash"] == png_pixel_hash(verify_png):
                # グレースケール維持・チャンネル数一致の確認。
                # djxl出力PNGのカラータイプで判定し、崩れていたら
                # JXLは配置しても元ファイルは削除しない (keep_reasons)。
                info = png_header_info(verify_png)
                expected_gray = prep.get("expected_grayscale")
                expected_alpha = prep.get("expected_alpha")
                if expected_gray:
                    if info is None:
                        prep["verify_problems"].append(
                            "JXLがグレースケールか確認できない")
                    elif info[3] not in (0, 4):
                        prep["verify_problems"].append(
                            "グレースケールがRGB化しているため"
                            "元ファイルを保持します")
                    elif expected_alpha is not None and \
                            (info[3] == 4) != bool(expected_alpha):
                        prep["verify_problems"].append(
                            "グレースケールのアルファ有無が"
                            "元と一致しないため元ファイルを保持します")
                return verify_png
        except Exception:
            pass
        return None

    def _run_capture(self, args, cwd=None):
        """stdoutも返す外部コマンド実行。(returncode, stdout, stderr)"""
        creationflags = 0
        if sys.platform == "win32":
            creationflags = subprocess.CREATE_NO_WINDOW
        with self._proc_lock:
            if self.cancelled:
                return -1, "", "中断されました"
            proc = subprocess.Popen(
                args, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                stdin=subprocess.DEVNULL, cwd=cwd,
                creationflags=creationflags)
            self._procs.add(proc)
        timeout = self.opts.subprocess_timeout
        try:
            try:
                out, err = proc.communicate(
                    timeout=timeout if timeout and timeout > 0 else None)
            except subprocess.TimeoutExpired:
                proc.terminate()
                try:
                    out, err = proc.communicate(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    out, err = proc.communicate()
                return -1, "", f"タイムアウト ({timeout:.0f}秒): {args[0]}"
            def _decode(b):
                try:
                    return b.decode("utf-8")
                except UnicodeDecodeError:
                    return b.decode("cp932", "replace")
            return (proc.returncode, _decode(out),
                    _decode(err).strip())
        finally:
            with self._proc_lock:
                self._procs.discard(proc)

    def _run_capture_progress(self, args, cwd=None, label="処理中…"):
        """進捗%をステータス行へ上書き表示しながら外部コマンドを実行。
        stdout中の "42%" を拾い、取れない間は経過時間だけ出す。
        ログには出さない (行を増やさない)。"""
        import re as _re
        creationflags = 0
        if sys.platform == "win32":
            creationflags = subprocess.CREATE_NO_WINDOW
        with self._proc_lock:
            if self.cancelled:
                return -1, "", "中断されました"
            proc = subprocess.Popen(
                args, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                stdin=subprocess.DEVNULL, cwd=cwd,
                creationflags=creationflags)
            self._procs.add(proc)
        chunks = {"out": [], "err": []}
        pct = {"value": None}

        def reader(stream, key):
            try:
                while True:
                    data = stream.read1(4096)
                    if not data:
                        break
                    chunks[key].append(data)
                    if key == "out":
                        text = data.decode("utf-8", "replace")
                        found = _re.findall(r"(\d{1,3})\s*%", text)
                        if found:
                            pct["value"] = min(100, int(found[-1]))
            except Exception:
                pass

        threads = [threading.Thread(target=reader,
                                     args=(proc.stdout, "out"),
                                     daemon=True),
                   threading.Thread(target=reader,
                                     args=(proc.stderr, "err"),
                                     daemon=True)]
        for t in threads:
            t.start()
        start = time.monotonic()
        timeout = self.opts.subprocess_timeout
        last_shown = None
        try:
            while proc.poll() is None:
                elapsed = time.monotonic() - start
                if timeout and timeout > 0 and elapsed > timeout:
                    proc.terminate()
                    try:
                        proc.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait()
                    return -1, "", f"タイムアウト ({timeout:.0f}秒): {args[0]}"
                if self.status:
                    mins, secs = divmod(int(elapsed), 60)
                    if pct["value"] is not None:
                        text = (f"{label} {pct['value']}% "
                                f"(経過 {mins}:{secs:02d})")
                    else:
                        text = f"{label} (経過 {mins}:{secs:02d})"
                    if text != last_shown:
                        last_shown = text
                        self.status(text)
                time.sleep(0.2)
            for t in threads:
                t.join(timeout=5)

            def _decode(b):
                try:
                    return b.decode("utf-8")
                except UnicodeDecodeError:
                    return b.decode("cp932", "replace")
            return (proc.returncode,
                    _decode(b"".join(chunks["out"])),
                    _decode(b"".join(chunks["err"])).strip())
        finally:
            with self._proc_lock:
                self._procs.discard(proc)

    def _sevenzip(self):
        return getattr(self.opts, "sevenzip", "") or find_tool("7z")

    def _extract_7z(self, archive: Path, dest_dir: Path):
        """7zを展開し、元のエントリ順序 [(rel, is_dir), ...] を返す。"""
        seven = self._sevenzip()
        if not seven:
            raise ValueError("7z.exe が見つからないため7zを処理できません "
                             "(7-Zipをインストールしてください)")
        rc, out, err = self._run_capture(
            [seven, "l", "-slt", "-sccUTF-8", "-pJXLCONV_NO_PASSWORD",
             "--",
             str(archive)])
        if rc != 0:
            raise ValueError(f"7z一覧取得失敗: {(err or out)[-300:]}")
        entries = []
        in_files = False
        current = {}
        for line in out.splitlines() + [""]:
            if line.strip() == "----------":
                in_files = True
                continue
            if not in_files:
                continue
            if not line.strip():
                if current.get("Path"):
                    rel = _safe_archive_relpath(current["Path"])
                    if rel is None:
                        raise ValueError(
                            f"危険なパスを含むため中止: {current['Path']!r}")
                    if current.get("Encrypted") == "+":
                        raise ValueError("パスワード付き7zのため中止")
                    entries.append(
                        (rel, current.get("Folder") == "+"
                         or current.get("Attributes", "").startswith("D")))
                current = {}
                continue
            if " = " in line:
                key, value = line.split(" = ", 1)
                current[key.strip()] = value.strip()
        rc, out, err = self._run_capture(
            [seven, "x", "-y", "-sccUTF-8", "-pJXLCONV_NO_PASSWORD",
             f"-o{dest_dir}", "--", str(archive)])
        if rc != 0:
            raise ValueError(f"7z展開失敗: {(err or out)[-300:]}")
        return entries

    def _repack_7z(self, dest_archive: Path, root: Path, entries,
                   changed_map):
        """展開フォルダを7zへ再圧縮する。元の順序を保ち、日時
        (作成/アクセス/更新) も格納する。"""
        seven = self._sevenzip()
        files = {}
        dirs = set()
        for dirpath, dirnames, filenames in os.walk(root):
            for dn in dirnames:
                dirs.add((Path(dirpath) / dn).relative_to(root).as_posix())
            for fn in filenames:
                if fn == ".repack_list.txt" and \
                        Path(dirpath) == root:
                    continue  # 7z用リストファイル自体は格納しない
                p = Path(dirpath) / fn
                files[p.relative_to(root).as_posix()] = p
        ordered = []
        seen = set()
        for _entry in entries:
            if isinstance(_entry, dict):
                rel, is_dir = _entry["rel"], _entry["is_dir"]
            else:
                rel, is_dir = _entry
            if is_dir:
                if rel in dirs and rel not in seen:
                    ordered.append(rel)
                    seen.add(rel)
            elif rel in files:
                ordered.append(rel)
                seen.add(rel)
            elif rel in changed_map and changed_map[rel] in files:
                ordered.append(changed_map[rel])
                seen.add(changed_map[rel])
                seen.add(rel)
        for rel in sorted(files):
            if rel not in seen:
                ordered.append(rel)
        # リストファイルはroot直下に置き、区切り文字なしの名前で
        # 渡す (絶対パスは空白で、相対パスは区切り文字で7zが
        # 誤解釈して失敗するため)
        list_file = root / ".repack_list.txt"
        # 7zが日本語名を正しく読めるようBOM付きUTF-8で書く
        list_file.write_text(
            "\n".join(ordered) + "\n",
            encoding="utf-8-sig")
        if dest_archive.exists():
            dest_archive.unlink()
        rc, out, err = self._run_capture_progress(
            [seven, "a", "-t7z", "-bsp1",
             "-mx=0" if self.opts.archive_compression == "store"
             else "-mx=7",
             "-sccUTF-8", "-mtm=on",
             # "--" を付けると @リストファイル が通常ファイル名として
             # 扱われて失敗するため付けない
             "-mta=on", "-mtc=on", "-r-", "-y",
             # 絶対パスで渡す (相対パスが "-" 始まりだと7zが
             # オプションと誤認するため)
             str(Path(dest_archive).resolve()),
             "@.repack_list.txt"], cwd=str(root),
            label=getattr(self, "_repack_label", "アーカイブ再圧縮中…"))
        if rc != 0:
            raise ValueError(f"7z再圧縮失敗: {(err or out)[-300:]}")
        rc, out, err = self._run_capture(
            [seven, "t", "-sccUTF-8", "-pJXLCONV_NO_PASSWORD", "--",
             str(dest_archive)])
        if rc != 0:
            raise ValueError(f"再圧縮7zの検証失敗: {(err or out)[-300:]}")

    def _rar(self):
        return getattr(self.opts, "rar", "") or find_tool("rar")

    def _repack_rar(self, dest_archive: Path, root: Path, entries,
                    changed_map):
        """展開フォルダをRARへ再圧縮する (rar.exe必須)。
        元の順序を保ち、日時も格納する。archive_compression が
        "store" なら無圧縮、"recovery" ならリカバリーレコード付き。"""
        rar = self._rar()
        if not rar:
            raise ValueError(
                "rar.exe が見つからないためRAR再圧縮できません "
                "(WinRARのインストールが必要です)")
        files = {}
        dirs = set()
        for dirpath, dirnames, filenames in os.walk(root):
            for dn in dirnames:
                dirs.add((Path(dirpath) / dn).relative_to(root).as_posix())
            for fn in filenames:
                if fn == ".repack_list.txt" and \
                        Path(dirpath) == root:
                    continue
                p = Path(dirpath) / fn
                files[p.relative_to(root).as_posix()] = p
        ordered = []
        seen = set()
        for _entry in entries:
            if isinstance(_entry, dict):
                rel, is_dir = _entry["rel"], _entry["is_dir"]
            else:
                rel, is_dir = _entry
            if is_dir:
                if rel in dirs and rel not in seen:
                    ordered.append(rel)
                    seen.add(rel)
            elif rel in files:
                ordered.append(rel)
                seen.add(rel)
            elif rel in changed_map and changed_map[rel] in files:
                ordered.append(changed_map[rel])
                seen.add(changed_map[rel])
                seen.add(rel)
        for rel in sorted(files):
            if rel not in seen:
                ordered.append(rel)
        list_file = root / ".repack_list.txt"
        list_file.write_text(
            "\n".join(o.replace("/", "\\") for o in ordered) + "\n",
            encoding="utf-8-sig")
        if dest_archive.exists():
            dest_archive.unlink()
        comp = getattr(self.opts, "archive_compression", "normal")
        switches = ["-y", "-o+", "-idcd", "-ep1", "-scul",
                    "-tsm", "-tsc", "-tsa"]
        if comp == "store":
            switches.append("-m0")
        else:
            switches.append("-m3")
            if comp == "recovery":
                switches.append("-rr3%")
        rc, out, err = self._run_capture_progress(
            [rar, "a"] + switches + [
                str(Path(dest_archive).resolve()),
                "@.repack_list.txt"], cwd=str(root),
            label=getattr(self, "_repack_label", "アーカイブ再圧縮中…"))
        if rc != 0:
            raise ValueError(f"RAR再圧縮失敗: {(err or out)[-300:]}")
        rc, out, err = self._run_capture(
            [rar, "t", "-idq", "--", str(dest_archive)])
        if rc != 0:
            raise ValueError(f"再圧縮RARの検証失敗: {(err or out)[-300:]}")
        # エントリ欠落チェック (日本語名が読めず欠落する事故防止)
        rc, out, err = self._run_capture(
            [rar, "lb", "-scul", "--", str(dest_archive)])
        if rc == 0:
            listed = [ln.strip().replace("\\", "/")
                      for ln in out.splitlines() if ln.strip()]
            expected = [o for o in ordered]
            missing = [o for o in expected
                       if o not in listed
                       and (o + "/") not in listed]
            if missing:
                raise ValueError(
                    "再圧縮RARにエントリが欠落しています: "
                    + ", ".join(missing[:5]))

    def _make_archive_workdir(self, archive: Path) -> Path:
        """アーカイブ展開用の一時フォルダを作る。
        アーカイブと同じフォルダに、他ファイルと混ざらない一意な名前
        (.jt<pid>-<乱数>) で作り、目印ファイルを置く。
        終了時に必ず削除される。同じフォルダに作れない場合や、
        パスが長くてWindowsの上限 (260文字) に近づく場合は
        システムの一時フォルダへフォールバックする。
        入れ子アーカイブで階層が深くなっても上限を超えないよう、
        名前は短く保つ。"""
        if len(str(archive)) > 140:
            return Path(tempfile.mkdtemp(prefix="jt_"))
        parent = archive.parent
        for _ in range(10):
            name = f".jt{os.getpid()}-{secrets.token_hex(3)}"
            candidate = parent / name
            try:
                candidate.mkdir()  # 既存なら失敗する (上書き・混在防止)
            except FileExistsError:
                continue
            except OSError as e:
                self.log(f"  警告: アーカイブと同じフォルダに一時フォルダを"
                         f"作れないためシステムの一時フォルダを使います: {e}")
                break
            try:
                (candidate / ".jxlconv-temp").write_text(
                    "無劣化JXL一括変換の一時フォルダです。"
                    "処理終了時に自動削除されます。\n",
                    encoding="utf-8")
            except OSError:
                pass
            return candidate
        return Path(tempfile.mkdtemp(prefix="jxlarchive_"))

    def _convert_archive(self, item: Item):
        """zip/7zを展開して中身を変換し、同じ形式で再圧縮して置き換える。
        アーカイブ自体の日時と、中身の各ファイルの日時をコピーする。
        変更が無い場合・失敗した場合は元のアーカイブをそのまま残す。"""
        archive = item.path
        if self._archive_depth >= _ARCHIVE_MAX_DEPTH:
            return False, "スキップ: アーカイブの入れ子が深すぎる"
        in_ext = archive.suffix.lower()
        if in_ext in (".zip", ".cbz"):
            in_fmt = "zip"
        elif in_ext in (".7z", ".cb7"):
            in_fmt = "7z"
        elif in_ext in (".rar", ".cbr"):
            in_fmt = "rar"
        else:
            in_fmt = "other"  # 7z.exeで展開のみ可能
        fmt = getattr(self.opts, "archive_format", "same")
        if fmt in ("zip", "7z", "rar"):
            out_fmt = fmt
            out_ext = (".cbr" if fmt == "rar" and in_ext == ".cbr"
                       else "." + fmt)
        elif in_fmt in ("zip", "7z"):
            # 元の形式: cbz/cb7 の拡張子もそのまま維持する
            out_fmt = in_fmt
            out_ext = in_ext
        elif in_fmt == "rar" and self._rar():
            # 元の形式: rar.exeがあればRARのまま再圧縮する
            out_fmt = "rar"
            out_ext = in_ext
        else:
            # 再圧縮できない形式はzipへ変換する (cbrはcbzへ)
            out_fmt = "zip"
            out_ext = ".cbz" if in_ext == ".cbr" else ".zip"
        dest_archive = archive.with_suffix(out_ext)
        # 中身が変換済みでも形式変更・無圧縮化だけ行う場合
        repack_anyway = dest_archive != archive or (
            getattr(self.opts, "archive_compression", "normal")
            == "store" and not self.opts.grayscale)
        # 参照書き換えだけでも再圧縮する (書き換えが無ければ後で中止)
        archive_only = repack_anyway or (
            getattr(self.opts, "rewrite_refs", False)
            and not self.opts.grayscale)
        if dest_archive != archive and dest_archive.exists():
            return False, (f"スキップ: 同名の {dest_archive.name} が"
                           "既に存在するため中止 (元はそのまま)")
        try:
            orig_stat = archive.stat()
        except OSError as e:
            return False, f"エラー: {e}"
        workdir = self._make_archive_workdir(archive)
        extract_dir = workdir / "x"
        extract_dir.mkdir()
        try:
            if in_fmt == "zip":
                entries, comment = _extract_zip(archive, extract_dir)
            else:
                entries = self._extract_7z(archive, extract_dir)
                comment = b""
            cleaned = (_cleanup_extract_dir(extract_dir)
                       if getattr(self.opts, "archive_cleanup", True)
                       else 0)
            if cleaned:
                self.log(f"  [{archive.name}] ゴミファイル・空フォルダ"
                         f" {cleaned}件を除去")
            inner_items = scan(
                [extract_dir], recursive=True,
                transplant_text=self.opts.transplant_text,
                grayscale=self.opts.grayscale,
                expand_palette=self.opts.expand_palette)
            ready = [it for it in inner_items if it.status == "ready"]
            for it in inner_items:
                if it.status != "ready":
                    rel = it.path.relative_to(extract_dir).as_posix()
                    self.log(f"  [{archive.name}] SKIP {rel}  {it.reason}")
            if not ready and not archive_only and not cleaned:
                return True, ("変更なし: 変換対象が無いため"
                              "アーカイブはそのまま")
            changed = 0
            failures = 0
            changed_map = {}
            self._archive_depth += 1
            try:
                for it in ready:
                    if self.cancelled:
                        return False, "中断しました (アーカイブはそのまま)"
                    rel = it.path.relative_to(extract_dir).as_posix()
                    success, msg = self.convert_one(it)
                    self.log(f"  [{archive.name}] {rel}  {msg}")
                    if success:
                        if not msg.startswith("変更なし"):
                            changed += 1
                            out_rel = it.output.relative_to(
                                extract_dir).as_posix()
                            if out_rel != rel:
                                changed_map[rel] = out_rel
                    elif msg.startswith("スキップ"):
                        pass
                    else:
                        failures += 1
            finally:
                self._archive_depth -= 1
            if failures:
                return False, (f"中身の変換で {failures}件失敗したため"
                               "再圧縮せずアーカイブはそのまま")
            if (getattr(self.opts, "rewrite_refs", False)
                    and not self.opts.grayscale):
                _cf, _refs = rewrite_image_refs(
                    extract_dir, True,
                    lambda m: self.log(f"  [{archive.name}] {m}"))
                if _refs:
                    changed = changed or 1
            # トップフォルダ1つだけの形はフラット化する
            flat = (_flatten_top_folder(extract_dir)
                    if getattr(self.opts, "archive_cleanup", True)
                    else None)
            if flat:
                self.log(f"  [{archive.name}] トップフォルダ"
                         f"「{flat}」を除去してフラット化")
                prefix = flat + "/"
                new_entries = []
                for entry in entries:
                    if isinstance(entry, dict):
                        if entry["rel"] == flat:
                            continue
                        if entry["rel"].startswith(prefix):
                            entry = dict(entry)
                            entry["rel"] = entry["rel"][len(prefix):]
                        new_entries.append(entry)
                    else:
                        rel, is_dir = entry
                        if rel == flat:
                            continue
                        if rel.startswith(prefix):
                            rel = rel[len(prefix):]
                        new_entries.append((rel, is_dir))
                entries = new_entries
                changed_map = {
                    (k[len(prefix):] if k.startswith(prefix) else k):
                    (v[len(prefix):] if v.startswith(prefix) else v)
                    for k, v in changed_map.items()}
            # 除去済みゴミ・空フォルダのエントリを落とす
            entries = [
                e for e in entries
                if not _is_junk_rel(
                    e["rel"] if isinstance(e, dict) else e[0])
                and not ((e["is_dir"] if isinstance(e, dict) else e[1])
                         and not (extract_dir / (
                             e["rel"] if isinstance(e, dict)
                             else e[0])).is_dir())]
            if changed == 0 and not repack_anyway \
                    and not cleaned and not flat:
                return True, ("変更なし: 変換できたファイルが無いため"
                              "アーカイブはそのまま")
            tmp_archive = _temp_sibling_path(archive, "repack")
            try:
                self._repack_label = f"アーカイブ再圧縮中… {archive.name}"
                if out_fmt == "zip":
                    _repack_zip(tmp_archive, extract_dir, entries,
                                comment, changed_map,
                                store=self.opts.archive_compression
                                == "store",
                                status=self.status,
                                label=self._repack_label)
                elif out_fmt == "rar":
                    self._repack_rar(tmp_archive, extract_dir, entries,
                                     changed_map)
                else:
                    self._repack_7z(tmp_archive, extract_dir, entries,
                                    changed_map)
                new_size = tmp_archive.stat().st_size
                if new_size > orig_stat.st_size * 2 \
                        and new_size - orig_stat.st_size > 100_000_000:
                    return False, (
                        f"中止: 再圧縮結果が {orig_stat.st_size:,} -> "
                        f"{new_size:,} bytes と大幅に膨らむため、"
                        "元のアーカイブをそのまま残します "
                        "(元ファイル保持や無圧縮形式が原因の可能性)")
                if dest_archive != archive and dest_archive.exists():
                    return False, (f"スキップ: 同名の {dest_archive.name} "
                                   "が既に存在するため中止 "
                                   "(元はそのまま)")
                _replace_with_retry(tmp_archive, dest_archive)
            finally:
                try:
                    tmp_archive.unlink(missing_ok=True)
                except OSError:
                    pass
            note = ""
            if dest_archive != archive:
                # 形式変更: 新アーカイブ配置後に元を削除する
                try:
                    archive.unlink()
                except OSError as e:
                    note = (f" / 警告: 元の {archive.name} を削除"
                            f"できませんでした ({e})")
                item.output_override = dest_archive
            _copy_file_times(item.archive_times or orig_stat,
                             dest_archive)
            ratio = new_size * 100 // max(1, orig_stat.st_size)
            return True, (f"OK アーカイブ再圧縮{out_ext} "
                          f"{orig_stat.st_size:,} -> "
                          f"{new_size:,} bytes ({ratio}%) / "
                          f"中身 {changed}件変換 / 日時コピー{note}")
        except Exception as e:
            return False, f"アーカイブ処理失敗 (元はそのまま): {e}"
        finally:
            shutil.rmtree(workdir, ignore_errors=True)

    def convert_all(self, items):
        ready = [it for it in items if it.status == "ready"]
        done = ok = 0
        saved = 0

        def record(it, success, msg):
            nonlocal done, ok, saved
            done += 1
            if success:
                ok += 1
                if not self.opts.grayscale:
                    try:
                        saved += it.size - it.output.stat().st_size
                    except OSError:
                        pass
            self.log(f"[{done}/{len(ready)}] {it.path}  {msg}")
            if self.progress:
                self.progress(done, len(ready), "")

        def run_sequential(seq):
            for it in seq:
                if self.cancelled:
                    self.log("中断しました。")
                    return
                if self.progress:
                    self.progress(done, len(ready), it.path.name)
                success, msg = self.convert_one(it)
                record(it, success, msg)

        if self.jobs > 1 and len(ready) > 1:
            # 通常ファイルだけ並列化し、アーカイブは1件ずつ順に処理
            # する (一時フォルダ・再圧縮の競合を避けるため)
            plain = [it for it in ready if it.kind != "archive"]
            archives = [it for it in ready if it.kind == "archive"]
            self.log(f"並列数 {self.jobs} で処理します"
                     f" (通常ファイル {len(plain)}件を並列、"
                     f"アーカイブ {len(archives)}件は順次)。")
            if plain:
                from concurrent.futures import (
                    ThreadPoolExecutor, as_completed)
                with ThreadPoolExecutor(
                        max_workers=self.jobs) as pool:
                    def _one(it):
                        if self.cancelled:
                            return False, "中断しました"
                        return self.convert_one(it)
                    futures = {pool.submit(_one, it): it
                               for it in plain}
                    for fut in as_completed(futures):
                        it = futures[fut]
                        if self.cancelled:
                            fut.cancel()
                        try:
                            success, msg = fut.result()
                        except Exception as e:
                            success, msg = False, f"エラー: {e!r}"
                        record(it, success, msg)
            if archives and not self.cancelled:
                run_sequential(archives)
            elif self.cancelled:
                self.log("中断しました。")
        else:
            run_sequential(ready)
        if (getattr(self.opts, "rewrite_refs", False)
                and not self.opts.grayscale and not self.cancelled
                and getattr(self.opts, "rewrite_roots", ())):
            for root in self.opts.rewrite_roots:
                rewrite_image_refs(
                    Path(root), self.opts.recursive, self.log)
        # 中断・失敗を「完了」と誤表示しない
        if self.cancelled:
            head = "中断"
        elif ok < len(ready):
            head = "終了 (失敗あり)"
        else:
            head = "完了"
        if self.opts.grayscale:
            self.log(f"{head}: グレースケール化 成功 {ok} / "
                     f"対象 {len(ready)} 件")
        else:
            self.log(f"{head}: 成功 {ok} / 対象 {len(ready)} 件、"
                     f"削減量 {saved:,} bytes")
        return ok, len(ready)


def summarize(items):
    lines = []
    by_kind = {}
    for it in items:
        by_kind.setdefault(it.kind, []).append(it)
    for kind in ("png", "webp", "jpeg", "bmp", "tga", "pnm", "qoi",
                 "jxl", "archive"):
        group = by_kind.get(kind, [])
        if not group:
            continue
        ready = [i for i in group if i.status == "ready"]
        label = "アーカイブ" if kind == "archive" else kind.upper()
        lines.append(
            f"{label}: 全{len(group)}件 / 変換対象{len(ready)}件 "
            f"({sum(i.size for i in ready):,} bytes) / "
            f"スキップ{len(group) - len(ready)}件")
    palette_ready = [i for i in items
                     if i.status == "ready" and getattr(i, "palette", False)]
    if palette_ready:
        lines.append(
            f"  パレット展開対象: {len(palette_ready)}件 "
            "(展開して変換、パレット番号・色一覧表は保持されません)")
    skipped = [i for i in items if i.status != "ready"]
    if skipped:
        reasons = {}
        for i in skipped:
            reasons[i.reason] = reasons.get(i.reason, 0) + 1
        for reason, count in sorted(reasons.items()):
            lines.append(f"  スキップ理由: {reason} … {count}件")
    return lines



# ---------------------------------------------------------------------------
# Deflate64 (ZIP method 9) 展開: 純Python実装
# libjxl公式zipはDeflate64圧縮で、zipfile/tar.exeでは展開できないため自前で展開する。
# Deflate64 = RFC1951 deflate + 64KB窓 + 距離コード30/31 (base 32769/49153, 14bit)
#             + 長さコード285 (base 3, 16bit)
# ---------------------------------------------------------------------------

_LENGTH_BASE = [3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31,
                35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 3]
_LENGTH_EXTRA = [0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2,
                 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 16]
_DIST_BASE = [1, 2, 3, 4, 5, 7, 9, 13, 17, 25, 33, 49, 65, 97, 129, 193,
              257, 385, 513, 769, 1025, 1537, 2049, 3073, 4097, 6145,
              8193, 12289, 16385, 24577, 32769, 49153]
_DIST_EXTRA = [0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6,
               7, 7, 8, 8, 9, 9, 10, 10, 11, 11, 12, 12, 13, 13, 14, 14]
_CLEN_ORDER = [16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15]

# 8bit reversal table
_REV8 = [int(f"{i:08b}"[::-1], 2) for i in range(256)]


def _rev15(v):
    return (_REV8[v & 0xFF] << 7) | (_REV8[(v >> 8) & 0x7F] >> 1)


def _build_table(lengths):
    """15bit peek用のハフマン表。entry = symbol<<4 | code_length。"""
    maxbits = max(lengths) if lengths else 0
    if maxbits == 0:
        return None
    bl_count = [0] * 16
    for ln in lengths:
        if ln:
            bl_count[ln] += 1
    code = 0
    next_code = [0] * 16
    for bits in range(1, 16):
        code = (code + bl_count[bits - 1]) << 1
        next_code[bits] = code
    table = [0] * 32768
    for symbol, ln in enumerate(lengths):
        if ln:
            c = next_code[ln]
            if c >= (1 << ln):
                raise ValueError("oversubscribed huffman code lengths")
            next_code[ln] += 1
            start = c << (15 - ln)
            count = 1 << (15 - ln)
            table[start:start + count] = [(symbol << 4) | ln] * count
    return table


def _fixed_tables():
    lit_lengths = [8] * 144 + [9] * 112 + [7] * 24 + [8] * 8
    dist_lengths = [5] * 32
    return _build_table(lit_lengths), _build_table(dist_lengths)


_FIXED = None


def inflate64(data: bytes, expected_size: int = -1) -> bytes:
    global _FIXED
    out = bytearray()
    pos = 0
    bitbuf = 0
    bitcnt = 0
    n = len(data)

    def bits(need):
        nonlocal pos, bitbuf, bitcnt
        while bitcnt < need:
            if pos >= n:
                # EOF後にゼロビットを供給し続けると破損入力で
                # 無限ループ/誤展開になるため、ここで打ち切る
                raise ValueError("unexpected EOF in deflate stream")
            bitbuf |= data[pos] << bitcnt
            pos += 1
            bitcnt += 8
        val = bitbuf & ((1 << need) - 1)
        bitbuf >>= need
        bitcnt -= need
        return val

    def decode(table):
        nonlocal pos, bitbuf, bitcnt
        if table is None:
            raise ValueError("empty huffman table")
        while bitcnt < 15 and pos < n:
            bitbuf |= data[pos] << bitcnt
            pos += 1
            bitcnt += 8
        # 末尾では15bitに満たないことがある。その場合上位はゼロとして
        # 表を引くが、実際に残っているビット数を超える符号はEOFとして扱う
        entry = table[_rev15(bitbuf & 0x7FFF)]
        ln = entry & 15
        if ln == 0:
            raise ValueError("invalid huffman code")
        if ln > bitcnt:
            raise ValueError("unexpected EOF in deflate stream")
        bitbuf >>= ln
        bitcnt -= ln
        return entry >> 4

    def check_size():
        if expected_size >= 0 and len(out) > expected_size:
            raise ValueError(
                f"size overrun: {len(out)} > {expected_size}")

    while True:
        bfinal = bits(1)
        btype = bits(2)
        if btype == 0:
            # stored: byte align
            drop = bitcnt % 8
            bitbuf >>= drop
            bitcnt -= drop
            # remaining bytes in bitbuf are whole bytes
            header = bytearray()
            while len(header) < 4:
                if bitcnt >= 8:
                    header.append(bitbuf & 0xFF)
                    bitbuf >>= 8
                    bitcnt -= 8
                elif pos < n:
                    header.append(data[pos])
                    pos += 1
                else:
                    raise ValueError("unexpected EOF in stored block")
            length = header[0] | (header[1] << 8)
            nlen = header[2] | (header[3] << 8)
            if nlen != (~length & 0xFFFF):
                raise ValueError("stored block NLEN mismatch")
            for _ in range(length):
                if bitcnt >= 8:
                    out.append(bitbuf & 0xFF)
                    bitbuf >>= 8
                    bitcnt -= 8
                elif pos < n:
                    out.append(data[pos])
                    pos += 1
                else:
                    raise ValueError("unexpected EOF in stored block")
            check_size()
        elif btype in (1, 2):
            if btype == 1:
                if _FIXED is None:
                    _FIXED = _fixed_tables()
                lit_table, dist_table = _FIXED
            else:
                hlit = bits(5) + 257
                hdist = bits(5) + 1
                hclen = bits(4) + 4
                clen_lengths = [0] * 19
                for i in range(hclen):
                    clen_lengths[_CLEN_ORDER[i]] = bits(3)
                clen_table = _build_table(clen_lengths)
                if clen_table is None:
                    raise ValueError("empty code-length huffman table")
                lengths = []
                total = hlit + hdist
                while len(lengths) < total:
                    sym = decode(clen_table)
                    if sym < 16:
                        lengths.append(sym)
                    elif sym == 16:
                        if not lengths:
                            raise ValueError("repeat with no previous length")
                        rep = 3 + bits(2)
                        lengths.extend([lengths[-1]] * rep)
                    elif sym == 17:
                        lengths.extend([0] * (3 + bits(3)))
                    else:
                        lengths.extend([0] * (11 + bits(7)))
                    if len(lengths) > total:
                        # 黙って切り詰めず、破損として扱う
                        raise ValueError("code lengths overrun")
                lit_table = _build_table(lengths[:hlit])
                dist_table = _build_table(lengths[hlit:])
                if lit_table is None:
                    raise ValueError("empty literal/length huffman table")
                # 距離符号長が全0 (後方参照なし) の動的ブロックは正当。
                # dist_table=None のまま進め、実際に距離コードが
                # 使われたときだけ decode() がエラーにする。
            while True:
                sym = decode(lit_table)
                if sym < 256:
                    out.append(sym)
                    check_size()
                elif sym == 256:
                    break
                else:
                    idx = sym - 257
                    if idx >= len(_LENGTH_BASE):
                        raise ValueError(f"invalid length symbol {sym}")
                    length = _LENGTH_BASE[idx]
                    extra = _LENGTH_EXTRA[idx]
                    if extra:
                        length += bits(extra)
                    if dist_table is None:
                        raise ValueError(
                            "distance code used but distance "
                            "huffman table is empty")
                    dsym = decode(dist_table)
                    if dsym >= len(_DIST_BASE):
                        raise ValueError(f"invalid distance symbol {dsym}")
                    dist = _DIST_BASE[dsym]
                    dextra = _DIST_EXTRA[dsym]
                    if dextra:
                        dist += bits(dextra)
                    if dist > len(out):
                        raise ValueError("distance too far back")
                    start = len(out) - dist
                    if dist >= length:
                        out += out[start:start + length]
                    else:
                        # overlapping copy
                        chunk = bytes(out[start:])
                        while length > 0:
                            take = min(length, len(chunk))
                            out += chunk[:take]
                            length -= take
                            chunk = bytes(out[start:])
                    check_size()
        else:
            raise ValueError(f"invalid block type {btype}")
        if bfinal:
            break
    if expected_size >= 0 and len(out) != expected_size:
        raise ValueError(f"size mismatch: {len(out)} != {expected_size}")
    return bytes(out)


# ---------------------------------------------------------------------------
# 外部ツールの更新 (cjxl/djxl/jxlinfo/dwebp/webpmux/cwebp/
# webpinfo/jpegtran)
# ---------------------------------------------------------------------------
# 公式配布元から最新版を取得し、このツール配下の tools/ に配置する。
# 既存のインストール先は触らない。tools/ があればそちらを優先する。
# jpegtran は IJG公式の単体exe (依存DLLなし) を、microsoft/winget-pkgs の
# マニフェストに記載された InstallerUrl / InstallerSha256 で検証して取得する。
# (libjpeg-turboのWindows配布は管理者権限の要るインストーラで jpeg62.dll に
#  依存するため、単体配置できるIJG版を採用する。)

TOOLS_DIR = SCRIPT_DIR / "tools"


def _parse_content_length(headers):
    """Content-Length ヘッダを int で返す。不正・負・無しは None
    (int変換で落ちたり、負値を総量と誤認したりしない)。"""
    try:
        raw = headers.get("Content-Length")
    except AttributeError:
        return None
    if raw is None:
        return None
    try:
        value = int(str(raw).strip())
    except (TypeError, ValueError):
        return None
    return value if value >= 0 else None


# _http_get で読む上限 (リリースJSON・配布ページ・マニフェスト用)。
# exe/zip本体は _download でストリーム取得する。
_MAX_HTTP_GET_BYTES = 16 << 20


def _curl_exe():
    """Windows同梱のcurl.exe (Schannel/Windows証明書ストア使用) を探す。"""
    import shutil
    candidates = []
    windir = os.environ.get("SystemRoot") or os.environ.get("windir")
    if windir:
        candidates.append(str(Path(windir) / "System32" / "curl.exe"))
    found = shutil.which("curl.exe") or shutil.which("curl")
    if found:
        candidates.append(found)
    for cand in candidates:
        if cand and Path(cand).is_file():
            return cand
    return None


def _is_ssl_error(exc):
    import ssl
    import urllib.error
    if isinstance(exc, ssl.SSLCertVerificationError):
        return True
    return (isinstance(exc, urllib.error.URLError)
            and isinstance(exc.reason, ssl.SSLCertVerificationError))


def _curl_get(url, timeout, accept=None):
    """curl.exeでGETし本文を返す。失敗時は例外。"""
    import subprocess
    curl = _curl_exe()
    if not curl:
        raise RuntimeError("curl.exeが見つかりません")
    cmd = [curl, "-fsSL", "--max-time", str(int(timeout)),
           "--max-filesize", str(_MAX_HTTP_GET_BYTES),
           "-A", f"jxl-lossless-converter/{VERSION}"]
    if accept:
        cmd += ["-H", f"Accept: {accept}"]
    cmd.append(url)
    proc = subprocess.run(cmd, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, timeout=timeout + 30)
    if proc.returncode != 0:
        raise RuntimeError(
            "curl.exeでの取得にも失敗しました: "
            + proc.stderr.decode("utf-8", "replace").strip()[:200])
    return proc.stdout


def _curl_download(url, dest: Path, timeout=600):
    import subprocess
    curl = _curl_exe()
    if not curl:
        raise RuntimeError("curl.exeが見つかりません")
    cmd = [curl, "-fsSL", "--max-time", str(int(timeout)),
           "--max-filesize", "2000000000",
           "-A", f"jxl-lossless-converter/{VERSION}",
           "-o", str(dest), url]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, timeout=timeout + 30)
    if proc.returncode != 0:
        raise RuntimeError(
            "curl.exeでのダウンロードにも失敗しました: "
            + proc.stderr.decode("utf-8", "replace").strip()[:200])


def _http_get(url, timeout=60):
    import urllib.request
    req = urllib.request.Request(
        url, headers={"User-Agent": f"jxl-lossless-converter/{VERSION}",
                      "Accept": "application/vnd.github+json"})
    try:
        resp_cm = urllib.request.urlopen(req, timeout=timeout)
    except Exception as exc:
        if not _is_ssl_error(exc):
            raise
        # 古いPythonのCAバンドル失効等。Windows証明書ストアを使う
        # curl.exeで再試行する (検証自体は省略しない)
        data = _curl_get(url, timeout,
                         accept="application/vnd.github+json")
        if len(data) > _MAX_HTTP_GET_BYTES:
            raise RuntimeError(f"応答が大きすぎます: {url}")
        return data
    with resp_cm as resp:
        declared = _parse_content_length(resp.headers)
        if declared is not None and declared > _MAX_HTTP_GET_BYTES:
            raise RuntimeError(
                f"応答が大きすぎます ({declared:,} bytes): {url}")
        data = resp.read(_MAX_HTTP_GET_BYTES + 1)
        if len(data) > _MAX_HTTP_GET_BYTES:
            raise RuntimeError(f"応答が大きすぎます: {url}")
        if declared is not None and len(data) != declared:
            raise RuntimeError(
                f"応答が途中で切れています ({len(data):,} / "
                f"{declared:,} bytes): {url}")
        return data


def _download(url, dest: Path, log):
    """url を dest へストリームダウンロードする。
    Content-Length があれば受信量と照合し、不一致 (途中切断等) は
    例外にする。不正な Content-Length は不明として扱う。"""
    import urllib.request
    req = urllib.request.Request(
        url, headers={"User-Agent": f"jxl-lossless-converter/{VERSION}"})
    try:
        resp_cm = urllib.request.urlopen(req, timeout=120)
    except Exception as exc:
        if not _is_ssl_error(exc):
            raise
        _curl_download(url, dest)
        log(f"  ダウンロード完了 (curl.exe経由) "
            f"{dest.stat().st_size:,} bytes")
        return
    with resp_cm as resp:
        total = _parse_content_length(resp.headers)
        done = 0
        with open(dest, "wb") as f:
            while True:
                chunk = resp.read(1 << 20)
                if not chunk:
                    break
                f.write(chunk)
                done += len(chunk)
                if total is not None and done > total:
                    raise RuntimeError(
                        f"ダウンロード量がContent-Lengthを超えています "
                        f"({done:,} > {total:,} bytes): {url}")
        if total is not None and done != total:
            raise RuntimeError(
                f"ダウンロードが途中で切れています ({done:,} / "
                f"{total:,} bytes): {url}")
        if total:
            log(f"  ダウンロード完了 {done:,} / {total:,} bytes")



def _extract_exes(zip_path: Path, wanted, dest_dir: Path, log):
    """zip内の wanted (exe名の集合) を dest_dir へ展開する。見つかった名前を返す。
    圧縮方式 0 (無圧縮) / 8 (deflate) / 9 (Deflate64) に対応し、CRCも検証する。
    zip全体はメモリに読まず、対象メンバーだけをseek読みする。
    方式0/8はストリーム展開し、方式9 (inflate64) は期待サイズを
    上限として展開する。展開結果が宣言サイズを超えたら破損とする。"""
    import binascii
    import zipfile
    zip_size = zip_path.stat().st_size
    members = {}  # exe名 -> ZipInfo (bin/配下を優先)
    with zipfile.ZipFile(zip_path) as zf:
        for info in zf.infolist():
            parts = [p for p in info.filename.replace("\\", "/").split("/")
                     if p not in ("", ".")]
            if not parts:
                continue
            name = parts[-1].lower()
            if name in wanted and not info.is_dir():
                in_bin = "bin" in [p.lower() for p in parts[:-1]]
                if name not in members or in_bin:
                    members[name] = info
    found = {}
    with open(zip_path, "rb") as f:
        for name, info in members.items():
            off = info.header_offset
            if off < 0 or off + 30 > zip_size:
                raise RuntimeError(
                    f"zipのローカルヘッダ位置が不正です: {info.filename}")
            f.seek(off)
            header = f.read(30)
            if header[:4] != b"PK\x03\x04":
                raise RuntimeError(
                    f"zipのローカルヘッダが不正です: {info.filename}")
            nlen, elen = struct.unpack("<HH", header[26:30])
            start = off + 30 + nlen + elen
            if start + info.compress_size > zip_size:
                raise RuntimeError(
                    f"zipメンバーがファイル末尾を超えています: {info.filename}")
            if info.compress_type not in (0, 8, 9):
                raise RuntimeError(
                    f"未対応のzip圧縮方式 {info.compress_type}: {info.filename}")
            dest = dest_dir / name
            crc = 0
            written = 0
            head_bytes = bytearray()
            try:
                with open(dest, "wb") as out:
                    def emit(piece):
                        nonlocal crc, written
                        if not piece:
                            return
                        written += len(piece)
                        if written > info.file_size:
                            raise RuntimeError(
                                f"展開結果が宣言サイズを超えています: "
                                f"{info.filename}")
                        if len(head_bytes) < 2:
                            head_bytes.extend(
                                piece[:2 - len(head_bytes)])
                        crc = binascii.crc32(piece, crc)
                        out.write(piece)

                    if info.compress_type == 9:
                        f.seek(start)
                        comp = f.read(info.compress_size)
                        if len(comp) != info.compress_size:
                            raise RuntimeError(
                                f"zipメンバーを読み切れませんでした: "
                                f"{info.filename}")
                        try:
                            emit(inflate64(comp, info.file_size))
                        except ValueError as e:
                            raise RuntimeError(
                                f"Deflate64展開失敗: {info.filename}: {e}"
                            ) from e
                    else:
                        decomp = zlib.decompressobj(-15) \
                            if info.compress_type == 8 else None
                        f.seek(start)
                        remaining = info.compress_size
                        while remaining > 0:
                            piece = f.read(min(1 << 20, remaining))
                            if not piece:
                                raise RuntimeError(
                                    f"zipメンバーを読み切れませんでした: "
                                    f"{info.filename}")
                            remaining -= len(piece)
                            if decomp is None:
                                emit(piece)
                            else:
                                try:
                                    emit(decomp.decompress(
                                        piece,
                                        info.file_size - written + 1))
                                    while decomp.unconsumed_tail:
                                        emit(decomp.decompress(
                                            decomp.unconsumed_tail,
                                            info.file_size - written + 1))
                                except zlib.error as e:
                                    raise RuntimeError(
                                        f"deflate展開失敗: "
                                        f"{info.filename}: {e}") from e
                        if decomp is not None:
                            try:
                                emit(decomp.flush(
                                    info.file_size - written + 1))
                            except zlib.error as e:
                                raise RuntimeError(
                                    f"deflate展開失敗: "
                                    f"{info.filename}: {e}") from e
                            if not decomp.eof:
                                raise RuntimeError(
                                    f"deflateストリームが途中で"
                                    f"終わっています: {info.filename}")
            except BaseException:
                try:
                    dest.unlink(missing_ok=True)
                except OSError:
                    pass
                raise
            if written != info.file_size or \
                    (crc & 0xFFFFFFFF) != info.CRC:
                try:
                    dest.unlink(missing_ok=True)
                except OSError:
                    pass
                raise RuntimeError(f"展開結果が壊れています: {info.filename}")
            if bytes(head_bytes) != b"MZ":
                try:
                    dest.unlink(missing_ok=True)
                except OSError:
                    pass
                raise RuntimeError(
                    f"展開結果がexe (MZヘッダ) ではありません: {info.filename}")
            found[name] = written
    for name in sorted(found):
        log(f"  {name} ({found[name]:,} bytes)")
    return found



def _atomic_copy(src: Path, dest: Path):
    """一時ファイルへコピーしてから os.replace で原子的に配置する。
    同期/ウイルススキャンのロックに備えて数回リトライする。"""
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = _temp_sibling_path(dest, "tmp")
    try:
        shutil.copyfile(src, tmp)
        try:
            # 既存destがあればそのモードを、無ければsrcのモードを引き継ぐ
            shutil.copymode(dest if dest.is_file() else src, tmp)
        except OSError:
            pass
        _replace_with_retry(tmp, dest)
    finally:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass


def _install_tools(new_dir: Path, versions: dict, log):
    """展開済みexeを tools/ へ原子的に配置する。途中失敗時は tools_prev
    からロールバックし、新旧混在状態を残さない。"""
    TOOLS_DIR.mkdir(exist_ok=True)
    prev_dir = SCRIPT_DIR / "tools_prev"
    prev_dir.mkdir(exist_ok=True)
    exes = sorted(new_dir.glob("*.exe"))
    # 旧版を退避 (ロールバック用)。退避できないものは記録しておく
    backed_up = {}
    for old in exes:
        dest = TOOLS_DIR / old.name
        if dest.is_file():
            _atomic_copy(dest, prev_dir / old.name)
            backed_up[old.name] = prev_dir / old.name
    versions_dest = TOOLS_DIR / "versions.json"
    versions_prev = None
    if versions_dest.is_file():
        _atomic_copy(versions_dest, prev_dir / "versions.json")
        versions_prev = prev_dir / "versions.json"
    replaced = []
    try:
        for exe in exes:
            _atomic_copy(exe, TOOLS_DIR / exe.name)
            replaced.append(exe.name)
        # versions.json は最後に原子的に書く (置き換えはロックに備えて
        # リトライする。失敗したら上のロールバックが走る)
        tmp = _temp_sibling_path(versions_dest, "tmp")
        try:
            tmp.write_text(json.dumps(versions, ensure_ascii=False, indent=2),
                           encoding="utf-8")
            if versions_dest.is_file():
                try:
                    shutil.copymode(versions_dest, tmp)
                except OSError:
                    pass
            _replace_with_retry(tmp, versions_dest)
        finally:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass
    except BaseException as e:
        log(f"配置に失敗したため旧版へロールバックします: {e}")
        rollback_errors = []
        for name in replaced:
            try:
                if name in backed_up:
                    _atomic_copy(backed_up[name], TOOLS_DIR / name)
                else:
                    (TOOLS_DIR / name).unlink(missing_ok=True)
            except OSError as rb_e:
                rollback_errors.append(f"{name}: {rb_e}")
        try:
            if versions_prev is not None:
                _atomic_copy(versions_prev, versions_dest)
            else:
                versions_dest.unlink(missing_ok=True)
        except OSError as rb_e:
            rollback_errors.append(f"versions.json: {rb_e}")
        if rollback_errors:
            raise RuntimeError(
                "配置失敗かつロールバックも一部失敗しました: "
                + "; ".join(rollback_errors)) from e
        raise


_JPEGTRAN_FALLBACK_VERSION = "10"
_JPEGTRAN_MANIFEST_BASE = (
    "https://raw.githubusercontent.com/microsoft/winget-pkgs/master/"
    "manifests/i/IJG/jpegtran")
_JPEGTRAN_LISTING_URL = (
    "https://api.github.com/repos/microsoft/winget-pkgs/contents/"
    "manifests/i/IJG/jpegtran")


def _version_sort_key(version: str):
    """バージョン文字列の比較キー (数字部分を数値として比べる)。"""
    import re
    parts = re.split(r"[^0-9]+", str(version))
    return tuple(int(x) if x else 0 for x in parts if x != "")


def _parse_jpegtran_manifest(text: str):
    """winget-pkgs の IJG.jpegtran.installer.yaml から
    PackageVersion / InstallerUrl / InstallerSha256 を取り出す。
    yamlライブラリは使わず正規表現で読む。取れなければ RuntimeError。"""
    import re
    url_m = re.search(r"^\s*InstallerUrl:\s*(\S+)\s*$", text, re.M)
    sha_m = re.search(r"^\s*InstallerSha256:\s*([0-9A-Fa-f]{64})\s*$",
                      text, re.M)
    ver_m = re.search(r"^PackageVersion:\s*(\S+)\s*$", text, re.M)
    if not url_m or not sha_m:
        raise RuntimeError(
            "jpegtran のwingetマニフェストから InstallerUrl / "
            "InstallerSha256 を読み取れませんでした")
    url = url_m.group(1).strip("'\"")
    if not url.lower().startswith("https://"):
        raise RuntimeError(
            f"jpegtran のInstallerUrlがhttpsではありません: {url}")
    return {"version": ver_m.group(1).strip("'\"") if ver_m else None,
            "url": url, "sha256": sha_m.group(1).lower()}


def _discover_jpegtran(log):
    """jpegtran の最新版情報 {version, url, sha256} を返す。
    winget-pkgs のバージョンフォルダ一覧から最高バージョンを選び、
    その installer マニフェストを読む。一覧取得に失敗した場合は
    既知のバージョンのマニフェストへフォールバックする。
    マニフェスト自体が読めなければ例外 (無言でスキップしない)。"""
    version = None
    try:
        listing = json.loads(_http_get(_JPEGTRAN_LISTING_URL))
        dirs = [e["name"] for e in listing
                if isinstance(e, dict) and e.get("type") == "dir"
                and e.get("name")]
        if dirs:
            version = max(dirs, key=_version_sort_key)
    except Exception as e:
        log(f"警告: jpegtran のバージョン一覧を取得できないため "
            f"既知の v{_JPEGTRAN_FALLBACK_VERSION} を確認します: {e}")
    if version is None:
        version = _JPEGTRAN_FALLBACK_VERSION
    manifest_url = (f"{_JPEGTRAN_MANIFEST_BASE}/{version}/"
                    "IJG.jpegtran.installer.yaml")
    try:
        text = _http_get(manifest_url).decode("utf-8", "replace")
    except Exception as e:
        raise RuntimeError(
            f"jpegtran のwingetマニフェストを取得できません "
            f"({manifest_url}): {e}") from e
    info = _parse_jpegtran_manifest(text)
    if not info["version"]:
        info["version"] = version
    return info


def _latest_libwebp_version(page: str):
    """配布ページ中の libwebp-*-windows-x64.zip から最新バージョンを返す。
    ページに旧バージョンのリンクが混ざっていても、最初に見つけたもの
    ではなく最大のものを選ぶ。見つからなければ None。"""
    import re
    versions = re.findall(
        r"libwebp-(\d+\.\d+\.\d+)-windows-x64\.zip", page)
    if not versions:
        return None
    return max(versions, key=_version_sort_key)


def update_tools(log):
    """libjxl / libwebp / jpegtran / 7-Zip の最新版を取得して
    tools/ へ配置する。成功したら {tool名: パス} を返す。失敗時は例外。
    どれか1つでも取得・検証に失敗したら全体を中止し、既存配置は変えない。"""
    import re

    # 展開先は一時フォルダ。最後にファイル単位で tools/ へコピーする
    # (同期フォルダ等ではフォルダのリネームが拒否されることがあるため)
    tmp = Path(tempfile.mkdtemp(prefix="jxltools_"))
    new_dir = tmp / "extracted"
    new_dir.mkdir(parents=True)
    versions = {}
    current = {}
    try:
        loaded = json.loads(
            (TOOLS_DIR / "versions.json").read_text(encoding="utf-8"))
        current = loaded if isinstance(loaded, dict) else {}
    except Exception:
        current = {}

    def already_latest(key, latest, exe_names):
        if current.get(key) != latest:
            return False
        # 存在するだけでは不十分: 0バイト/破損exeを「最新」と誤認しない
        unhealthy = [n for n in exe_names if not _exe_healthy(TOOLS_DIR / n)]
        if unhealthy:
            log(f"警告: {key} は最新版のはずですが "
                f"{', '.join(unhealthy)} が破損しているため再取得します")
            return False
        return True
    try:
        # --- libjxl (GitHub公式リリース、SHA-256検証付き) ---
        log("libjxl の最新版を確認中…")
        release = json.loads(_http_get(
            "https://api.github.com/repos/libjxl/libjxl/releases/latest"))
        tag = release["tag_name"]
        asset = next((a for a in release["assets"]
                      if a["name"] == "jxl-x64-windows-static.zip"), None)
        if asset is None:
            raise RuntimeError("libjxl のWindows用zipが見つかりません")
        versions["libjxl"] = tag
        if already_latest("libjxl", tag,
                               ("cjxl.exe", "djxl.exe", "jxlinfo.exe")):
            log(f"libjxl {tag} は既に最新です (ダウンロード省略)")
        else:
            log(f"libjxl {tag} をダウンロード中… ({asset['size']:,} bytes)")
            zip_path = tmp / asset["name"]
            _download(asset["browser_download_url"], zip_path, log)
            digest = (asset.get("digest") or "").strip().lower() \
                .removeprefix("sha256:")
            if not re.fullmatch(r"[0-9a-f]{64}", digest):
                digest = ""
            if not digest:
                # 検証を無言でスキップしない。digestが無い配布は信頼できない
                raise RuntimeError(
                    "libjxl zipのSHA-256 digestがGitHubから取得できないため、"
                    "検証なしの更新を中止します。")
            actual = sha256_file(zip_path)
            if actual != digest:
                raise RuntimeError(
                    f"libjxl zipのSHA-256が一致しません (期待 {digest[:16]}… / "
                    f"実際 {actual[:16]}…)。中止します。")
            log("  SHA-256検証OK")
            found = _extract_exes(zip_path,
                                  {"cjxl.exe", "djxl.exe", "jxlinfo.exe"},
                                  new_dir, log)
            if set(found) != {"cjxl.exe", "djxl.exe", "jxlinfo.exe"}:
                raise RuntimeError(
                    "libjxl zip内に cjxl.exe/djxl.exe/jxlinfo.exe が"
                    f"揃っていません (取得: {sorted(found)})")

        # --- libwebp (Google公式配布) ---
        log("libwebp の最新版を確認中…")
        page = _http_get(
            "https://developers.google.com/speed/webp/docs/precompiled"
        ).decode("utf-8", "replace")
        webp_ver = _latest_libwebp_version(page)
        if not webp_ver:
            raise RuntimeError("libwebp の最新バージョンを特定できません")
        versions["libwebp"] = webp_ver
        if already_latest("libwebp", webp_ver,
                               ("dwebp.exe", "webpmux.exe", "cwebp.exe",
                                "webpinfo.exe")):
            log(f"libwebp {webp_ver} は既に最新です (ダウンロード省略)")
        else:
            url = ("https://storage.googleapis.com/downloads.webmproject.org/"
                   f"releases/webp/libwebp-{webp_ver}-windows-x64.zip")
            log(f"libwebp {webp_ver} をダウンロード中…")
            # libwebp公式配布にはSHA-256が公開されていない。無言で済ませず
            # 明示し、代わりにzip内CRCとexeのMZヘッダ検証を行う
            log("  警告: libwebp公式配布にはSHA-256が公開されていないため、"
                "HTTPS取得 + zip内CRC + MZヘッダ検証のみで確認します")
            zip_path = tmp / f"libwebp-{webp_ver}-windows-x64.zip"
            _download(url, zip_path, log)
            found = _extract_exes(
                zip_path,
                {"dwebp.exe", "webpmux.exe", "cwebp.exe", "webpinfo.exe"},
                new_dir, log)
            if set(found) != {"dwebp.exe", "webpmux.exe", "cwebp.exe",
                              "webpinfo.exe"}:
                raise RuntimeError(
                    "libwebp zip内に dwebp.exe/webpmux.exe/cwebp.exe/"
                    f"webpinfo.exe が揃っていません (取得: {sorted(found)})")

        # --- jpegtran (IJG公式単体exe、wingetマニフェストのSHA-256検証付き) ---
        log("jpegtran の最新版を確認中…")
        jt = _discover_jpegtran(log)
        versions["jpegtran"] = jt["version"]
        if already_latest("jpegtran", jt["version"], ("jpegtran.exe",)):
            log(f"jpegtran {jt['version']} は既に最新です "
                "(ダウンロード省略)")
        else:
            log(f"jpegtran {jt['version']} をダウンロード中… ({jt['url']})")
            exe_path = tmp / "jpegtran.exe"
            _download(jt["url"], exe_path, log)
            actual = sha256_file(exe_path)
            if actual != jt["sha256"]:
                raise RuntimeError(
                    f"jpegtran.exeのSHA-256がwingetマニフェストと"
                    f"一致しません (期待 {jt['sha256'][:16]}… / "
                    f"実際 {actual[:16]}…)。中止します。")
            log("  SHA-256検証OK (winget-pkgsマニフェスト)")
            if not _exe_healthy(exe_path):
                raise RuntimeError(
                    "ダウンロードした jpegtran.exe がexe "
                    "(MZヘッダ) ではありません。中止します。")
            shutil.copyfile(exe_path, new_dir / "jpegtran.exe")
            log(f"  jpegtran.exe ({exe_path.stat().st_size:,} bytes)")

        # --- 7-Zip (公式GitHubリリース、SHA-256検証付き) ---
        # extraパッケージ内の単体exe 7za.exe を tools/7z.exe として配置する。
        # extra自体が.7z形式のため、同じリリースの展開専用 7zr.exe で開く。
        log("7-Zip の最新版を確認中…")
        release7 = json.loads(_http_get(
            "https://api.github.com/repos/ip7z/7zip/releases/latest"))
        tag7 = release7["tag_name"]
        assets7 = {a["name"]: a for a in release7["assets"]}
        extra_asset = next(
            (a for name, a in assets7.items()
             if re.fullmatch(r"7z\d+-extra\.7z", name)), None)
        zr_asset = assets7.get("7zr.exe")
        if extra_asset is None or zr_asset is None:
            raise RuntimeError(
                "7-Zip 公式リリースに extra パッケージ / 7zr.exe が"
                "見つかりません")
        versions["7zip"] = tag7
        if already_latest("7zip", tag7, ("7z.exe",)):
            log(f"7-Zip {tag7} は既に最新です (ダウンロード省略)")
        else:
            log(f"7-Zip {tag7} をダウンロード中… "
                f"({extra_asset['name']} + 7zr.exe)")
            for asset in (extra_asset, zr_asset):
                dest = tmp / asset["name"]
                _download(asset["browser_download_url"], dest, log)
                digest = (asset.get("digest") or "").strip().lower() \
                    .removeprefix("sha256:")
                if not re.fullmatch(r"[0-9a-f]{64}", digest):
                    raise RuntimeError(
                        f"{asset['name']} のSHA-256 digestがGitHubから"
                        "取得できないため、検証なしの更新を中止します。")
                actual = sha256_file(dest)
                if actual != digest:
                    raise RuntimeError(
                        f"{asset['name']} のSHA-256が一致しません "
                        f"(期待 {digest[:16]}… / 実際 {actual[:16]}…)。"
                        "中止します。")
            log("  SHA-256検証OK (extra / 7zr.exe)")
            zr_path = tmp / "7zr.exe"
            if not _exe_healthy(zr_path):
                raise RuntimeError(
                    "ダウンロードした 7zr.exe がexe (MZヘッダ) では"
                    "ありません。中止します。")
            extract7 = tmp / "7zextra"
            extract7.mkdir()
            creationflags = 0
            if sys.platform == "win32":
                creationflags = subprocess.CREATE_NO_WINDOW
            proc = subprocess.run(
                [str(zr_path), "x", "-y", f"-o{extract7}", "--",
                 str(tmp / extra_asset["name"]), "x64/7za.exe"],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                stdin=subprocess.DEVNULL, timeout=300,
                creationflags=creationflags)
            za_path = extract7 / "x64" / "7za.exe"
            if proc.returncode != 0 or not _exe_healthy(za_path):
                detail = (proc.stderr or proc.stdout).decode(
                    "utf-8", "replace").strip()[-300:]
                raise RuntimeError(
                    f"7-Zip extra から 7za.exe を取り出せません: {detail}")
            shutil.copyfile(za_path, new_dir / "7z.exe")
            log(f"  7z.exe (7za.exe、{za_path.stat().st_size:,} bytes)")

        if not any(new_dir.glob("*.exe")):
            log(f"いずれも最新版です: libjxl {versions['libjxl']} / "
                f"libwebp {versions['libwebp']} / "
                f"jpegtran {versions['jpegtran']} / "
                f"7-Zip {versions['7zip']}")
            return {name: str(TOOLS_DIR / f"{name}.exe")
                    for name in _UPDATER_TOOLS}

        versions["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")

        # --- tools/ へ原子的に配置 (失敗時は tools_prev からロールバック) ---
        _install_tools(new_dir, versions, log)
        log(f"更新完了: libjxl {versions['libjxl']} / "
            f"libwebp {versions['libwebp']} / "
            f"jpegtran {versions['jpegtran']} / "
            f"7-Zip {versions['7zip']} -> {TOOLS_DIR}")
        return {name: str(TOOLS_DIR / f"{name}.exe")
                for name in _UPDATER_TOOLS}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def tool_versions_text(cfg):
    """現在のツール配置とバージョン表示用テキスト。"""
    parts = []
    vfile = TOOLS_DIR / "versions.json"
    if vfile.is_file():
        try:
            v = json.loads(vfile.read_text(encoding="utf-8"))
            if not isinstance(v, dict):
                raise ValueError("versions.json がdictではない")
            parts.append(f"libjxl {v.get('libjxl', '?')} / "
                         f"libwebp {v.get('libwebp', '?')} / "
                         f"jpegtran {v.get('jpegtran', '?')} / "
                         f"7-Zip {v.get('7zip', '?')} "
                         f"(更新 {v.get('updated_at', '?')})")
        except Exception:
            pass
    for name in _UPDATER_TOOLS:
        parts.append(f"{name}: {cfg.get(name) or '見つかりません'}")
    return " / ".join(parts)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _cli_effective_settings(args, cfg):
    """CLIの実効設定。明示指定が無ければ config.json (GUIで保存した設定) を
    尊重する。effort は 5/7/9 以外なら警告して7に倒す。"""
    def pick(value, cfg_key, default):
        return cfg.get(cfg_key, default) if value is None else value
    effort = pick(getattr(args, "effort", None), "effort", 7)
    warnings = []
    if effort not in (5, 7, 9):
        warnings.append(
            f"警告: effort={effort!r} は 5/7/9 のいずれでもないため7を使います")
        effort = 7
    settings = {
        "effort": effort,
        "delete_original": bool(pick(
            getattr(args, "delete_original", None), "delete_original", True)),
        "skip_if_larger": bool(pick(
            getattr(args, "skip_if_larger", None), "skip_if_larger", True)),
        "transplant_text": bool(pick(
            getattr(args, "transplant_text", None), "transplant_text", True)),
        "transplant_phys": bool(pick(
            getattr(args, "transplant_phys", None), "transplant_phys", True)),
        "recursive": bool(pick(
            getattr(args, "recursive", None), "recursive", True)),
        # グレースケール化は config に保存せず、明示指定のときだけ有効
        "grayscale": bool(getattr(args, "grayscale", False)),
        "expand_palette": bool(pick(
            getattr(args, "expand_palette", None), "expand_palette", False)),
        "archive_format": pick(
            getattr(args, "archive_format", None),
            "archive_format", "same"),
        "jobs": pick(getattr(args, "jobs", None), "jobs", 1),
        "archive_compression": pick(
            getattr(args, "archive_compression", None),
            "archive_compression", "normal"),
        "rewrite_refs": pick(getattr(args, "rewrite_refs", None),
                             "rewrite_refs", False),
        "archive_cleanup": pick(
            getattr(args, "archive_cleanup", None),
            "archive_cleanup", True),
        "discard_unknown_metadata": bool(pick(
            getattr(args, "discard_unknown_metadata", None),
            "discard_unknown_metadata", False)),
    }
    return settings, warnings


def run_cli(args) -> int:
    cfg = load_config()
    settings, warnings = _cli_effective_settings(args, cfg)
    for w in warnings:
        _safe_print(w)
    roots = [Path(f) for f in dedupe_target_paths(args.folders)]
    missing = [r for r in roots if not r.exists()]
    for r in missing:
        _safe_print(f"見つかりません: {r}")
    roots = [r for r in roots if r.exists()]
    if not roots:
        return 2
    if not cfg["cjxl"] or not cfg["djxl"]:
        _safe_print("cjxl / djxl が見つかりません。config.json でパスを指定してください。")
        return 2
    items = scan(roots, recursive=settings["recursive"],
                 transplant_text=settings["transplant_text"],
                   transplant_phys=settings["transplant_phys"],
                 grayscale=settings["grayscale"],
                 expand_palette=settings["expand_palette"])
    for line in summarize(items):
        _safe_print(line)
    if args.scan_only:
        for it in items:
            if it.status != "ready":
                _safe_print(f"SKIP {it.path}  {it.reason}")
        return 1 if missing else 0
    ready = [i for i in items if i.status == "ready"]
    if not ready and not (settings["rewrite_refs"]
                          and not settings["grayscale"]):
        _safe_print("変換対象がありません。")
        return 1 if missing else 0
    delete = settings["delete_original"]
    # 実効設定を必ず表示する (config.json由来でも見えるように)
    _safe_print(f"設定: effort={settings['effort']} / "
          f"元ファイル削除={'する' if delete else 'しない'} / "
          f"JXLが大きい場合は{'変換しない' if settings['skip_if_larger'] else '変換する'} / "
          f"テキスト移植={'する' if settings['transplant_text'] else 'しない'} / "
          f"サブフォルダ={'含める' if settings['recursive'] else '含めない'} / "
          f"グレースケール化={'する (同形式で置き換え、JXL化しない、元には戻せません)' if settings['grayscale'] else 'しない'} / "
          f"パレット展開={'する (番号・色表は保持されない)' if settings['expand_palette'] else 'しない (パレット形式はスキップ)'} / "
          f"未知メタデータ={'破棄して進める (ログに明示)' if settings['discard_unknown_metadata'] else 'あれば中止して原本保持'}")
    if not args.yes:
        try:
            ans = input(f"{len(ready)}件を変換します。"
                        + ("成功した元ファイルは削除されます。"
                           if delete else "")
                        + " よろしいですか? [y/N] ")
        except EOFError:
            # stdinが閉じている (パイプ・リダイレクト等) 場合は
            # 確認が取れていないので変換せず中止する
            _safe_print("入力を受け付けられないため中止しました。")
            return 0
        except KeyboardInterrupt:
            _safe_print("中止しました。")
            return 130
        if ans.strip().lower() not in ("y", "yes"):
            _safe_print("中止しました。")
            return 0
    opts = Options(cjxl=cfg["cjxl"], djxl=cfg["djxl"], dwebp=cfg["dwebp"],
                   webpmux=cfg["webpmux"], jpegtran=cfg.get("jpegtran", ""), cwebp=cfg.get("cwebp", ""),
                   sevenzip=cfg.get("7z", ""), rar=cfg.get("rar", ""),
                   grayscale=settings["grayscale"],
                   expand_palette=settings["expand_palette"],
                   discard_unknown_metadata=
                   settings["discard_unknown_metadata"],
                   effort=settings["effort"],
                   delete_original=delete,
                   skip_if_larger=settings["skip_if_larger"],
                   transplant_text=settings["transplant_text"],
                   transplant_phys=settings["transplant_phys"],
                   archive_format=settings["archive_format"]
                   if settings["archive_format"] in ("same", "zip", "7z", "rar")
                   else "same",
                   jobs=settings["jobs"]
                   if settings["jobs"] in (1, 2, 4, "auto", "1", "2", "4")
                   else 1,
                   archive_compression=settings["archive_compression"]
                   if settings["archive_compression"] in ("normal", "store", "recovery")
                   else "normal",
                   rewrite_refs=bool(settings["rewrite_refs"]),
                   archive_cleanup=bool(settings["archive_cleanup"]),
                   rewrite_roots=tuple(roots),
                   recursive=settings["recursive"])
    log_path = SCRIPT_DIR / time.strftime("jxl_lossless_converter_%Y%m%d-%H%M%S.log")
    try:
        log_file = open(log_path, "a", encoding="utf-8")
    except OSError as e:
        _safe_print(f"警告: ログファイルを作成できません ({e})。画面表示のみで続行します。")
        log_file = None

    log_state = {"file": log_file, "warned": False}

    def log(msg):
        _safe_print(msg)
        if log_state["file"] is not None:
            try:
                log_state["file"].write(msg + "\n")
                log_state["file"].flush()
            except OSError as e:
                # 無言でログを失わない: 一度だけ警告して画面表示のみにする
                log_state["file"] = None
                if not log_state["warned"]:
                    log_state["warned"] = True
                    _safe_print(
                        f"警告: ログファイルへ書き込めなくなりました ({e})。"
                        "以降は画面表示のみで続行します。")

    conv = Converter(
        opts, log,
        status=lambda msg: _safe_print("\r" + msg + "   ",
                                       end="", flush=True))
    try:
        ok, total = conv.convert_all(items)
    except KeyboardInterrupt:
        conv.cancel()
        log("Ctrl+Cで中断しました。")
        return 130
    finally:
        if log_state["file"] is not None:
            try:
                log_state["file"].close()
            except OSError:
                pass
    if log_file is not None and not log_state["warned"]:
        _safe_print(f"ログ: {log_path}")
    # 失敗・中断・見つからない対象があれば非ゼロで返す
    # (スクリプトから成否を判定できるように)
    if conv.cancelled:
        return 130
    if ok < total or missing:
        return 1
    return 0


def restore_png(jxl_path, out_path, djxl, timeout=3600.0) -> int:
    """--restore-png 本体。検証してから djxl で復元し、テキスト原文も戻す。
    戻り値は終了コード (0=成功、1=失敗、2=入力・指定の誤り)。"""
    jxl_path, out_path = Path(jxl_path), Path(out_path)
    if jxl_path.suffix.lower() != ".jxl":
        _safe_print(f"入力は .jxl ファイルを指定してください: {jxl_path}")
        return 2
    if out_path.suffix.lower() != ".png":
        _safe_print(f"出力は .png ファイルを指定してください: {out_path}")
        return 2
    if not jxl_path.is_file():
        _safe_print(f"入力ファイルが見つかりません: {jxl_path}")
        return 2
    if _norm_key(jxl_path) == _norm_key(out_path):
        _safe_print("入力と出力に同じパスは指定できません "
              f"(元ファイルが壊れます): {jxl_path}")
        return 2
    if out_path.is_dir():
        _safe_print(f"出力先がフォルダです: {out_path}")
        return 2
    if not out_path.parent.is_dir():
        _safe_print(f"出力先フォルダがありません: {out_path.parent}")
        return 2
    if not djxl or not _is_usable_file(djxl):
        _safe_print("djxl が見つかりません。")
        return 2
    if out_path.exists():
        _safe_print(f"警告: 既存の出力ファイルを上書きします: {out_path}")
    creationflags = 0
    if sys.platform == "win32":
        creationflags = subprocess.CREATE_NO_WINDOW
    try:
        rc = subprocess.run(
            [djxl, str(jxl_path), str(out_path)],
            timeout=timeout if timeout and timeout > 0 else None,
            creationflags=creationflags).returncode
    except subprocess.TimeoutExpired:
        _safe_print(f"djxl がタイムアウト ({timeout:.0f}秒) のため停止しました。")
        return 1
    except OSError as e:
        _safe_print(f"djxl を実行できませんでした: {e}")
        return 1
    if rc != 0 or not out_path.is_file():
        _safe_print("djxl での復元に失敗しました。")
        return 1
    try:
        with open(out_path, "rb") as f:
            signature = f.read(8)
    except OSError as e:
        _safe_print(f"復元結果を読み取れませんでした: {e}")
        return 1
    if signature != b"\x89PNG\r\n\x1a\n":
        _safe_print(f"復元結果がPNGではありません: {out_path}")
        return 1
    try:
        chunks = read_text_uuid_box(jxl_path)
    except Exception as e:
        _safe_print(f"警告: テキスト原文を読み出せませんでした ({e})。"
              f"画像のみ復元: {out_path}")
        return 0
    if chunks:
        try:
            restore_png_text_chunks(out_path, chunks)
        except Exception as e:
            _safe_print(f"テキストチャンクの復元に失敗しました: {e}"
                  f" (画像は復元済み: {out_path})")
            return 1
        _safe_print(f"テキストチャンク {len(chunks)} 件を復元しました: {out_path}")
    else:
        _safe_print(f"移植テキストはありません。画像のみ復元: {out_path}")
    return 0


# CLI専用オプション (GUI起動時に黙って無視しないための検出用)
_CLI_ONLY_OPTIONS = (
    ("effort", "--effort"), ("recursive", "--recursive/--no-recursive"),
    ("delete_original", "--delete/--no-delete"),
    ("skip_if_larger", "--skip-if-larger/--allow-larger"),
    ("transplant_text", "--transplant-text/--no-transplant-text"),
    ("expand_palette", "--expand-palette/--no-expand-palette"),
    ("discard_unknown_metadata",
     "--discard-unknown-metadata/--no-discard-unknown-metadata"),
    ("grayscale", "--grayscale"), ("yes", "--yes"),
    ("archive_format", "--archive-format"), ("jobs", "--jobs"),
    ("archive_compression", "--archive-compression"),
    ("rewrite_refs", "--rewrite-refs"),
    ("archive_cleanup", "--no-archive-cleanup"),
)


def cli_only_options_used(args):
    """明示指定されたCLI専用オプション名のリストを返す。
    None/False が既定のものは未指定とみなす。"""
    used = []
    for attr, label in _CLI_ONLY_OPTIONS:
        value = getattr(args, attr, None)
        if value is not None and value is not False:
            used.append(label)
    return used


# ---------------------------------------------------------------------------
# Windows ドラッグ＆ドロップ (WM_DROPFILES)
# ---------------------------------------------------------------------------

def enable_windows_drop(widget, callback, log=None):
    """widget とその子ウィジェット全体でファイル/フォルダのドロップを受け付ける。
    callback(paths: list[str]) が呼ばれる。Windows以外では何もしない。"""
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        shell32 = ctypes.windll.shell32
        WM_DROPFILES = 0x0233
        GWLP_WNDPROC = -4
        MSGFLT_ALLOW = 1

        LRESULT = ctypes.c_ssize_t
        WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT,
                                     wintypes.WPARAM, wintypes.LPARAM)
        user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
        user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
        user32.SetWindowLongPtrW.restype = ctypes.c_ssize_t
        user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int,
                                             ctypes.c_ssize_t]
        shell32.DragAcceptFiles.argtypes = [wintypes.HWND, wintypes.BOOL]
        user32.ChangeWindowMessageFilterEx.argtypes = [
            wintypes.HWND, wintypes.UINT, wintypes.DWORD, ctypes.c_void_p]
        user32.CallWindowProcW.restype = LRESULT
        user32.CallWindowProcW.argtypes = [ctypes.c_ssize_t, wintypes.HWND,
                                           wintypes.UINT, wintypes.WPARAM,
                                           wintypes.LPARAM]
        user32.DefWindowProcW.restype = LRESULT
        user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT,
                                          wintypes.WPARAM, wintypes.LPARAM]
        shell32.DragFinish.argtypes = [wintypes.HANDLE]
        shell32.DragQueryFileW.restype = wintypes.UINT
        shell32.DragQueryFileW.argtypes = [wintypes.HANDLE, wintypes.UINT,
                                           wintypes.LPWSTR, wintypes.UINT]
        user32.GetParent.restype = wintypes.HWND
        user32.GetParent.argtypes = [wintypes.HWND]

        old_procs = {}

        def wndproc(hwnd, msg, wparam, lparam):
            if msg == WM_DROPFILES:
                paths = []
                try:
                    count = shell32.DragQueryFileW(wparam, 0xFFFFFFFF, None, 0)
                    for i in range(count):
                        length = shell32.DragQueryFileW(wparam, i, None, 0)
                        buf = ctypes.create_unicode_buffer(length + 1)
                        shell32.DragQueryFileW(wparam, i, buf, length + 1)
                        paths.append(buf.value)
                except Exception as e:
                    if log:
                        widget.after(0, log, f"ドロップ処理エラー: {e!r}")
                finally:
                    # 例外時もドロップハンドルを必ず解放する
                    try:
                        shell32.DragFinish(wparam)
                    except Exception:
                        pass
                if paths:
                    if log:
                        widget.after(0, log,
                                     f"ドロップ受信: {len(paths)}件")
                    widget.after(0, callback, paths)
                return 0
            old = old_procs.get(hwnd)
            if not old:
                # 元のウィンドウプロシージャが取れていない場合は
                # CallWindowProcW(0, ...) で落ちないよう既定処理へ回す
                return user32.DefWindowProcW(hwnd, msg, wparam, lparam)
            return user32.CallWindowProcW(old, hwnd, msg, wparam, lparam)

        new_proc = WNDPROC(wndproc)
        # GCされないよう参照を保持する
        widget._drop_proc_ref = new_proc
        widget._drop_old_procs = old_procs

        def hook_hwnd(hwnd):
            if not hwnd or hwnd in old_procs:
                return False
            old = user32.GetWindowLongPtrW(hwnd, GWLP_WNDPROC)
            if not old:
                # 取得失敗 (0) のままフックすると、後で
                # CallWindowProcW(0, ...) となりアクセス違反の恐れがある。
                # このウィンドウはフックせずに諦める。
                if log:
                    log("警告: ウィンドウプロシージャを取得できないため"
                        "一部のウィンドウでドロップを受け付けません")
                return False
            old_procs[hwnd] = old
            previous = user32.SetWindowLongPtrW(
                hwnd, GWLP_WNDPROC,
                ctypes.cast(new_proc, ctypes.c_void_p).value)
            if not previous:
                # 設定失敗。元のプロシージャは非0だったはずなので、
                # 0が返るのは失敗とみなして登録を取り消す
                del old_procs[hwnd]
                if log:
                    log("警告: ウィンドウプロシージャを設定できないため"
                        "一部のウィンドウでドロップを受け付けません")
                return False
            shell32.DragAcceptFiles(hwnd, True)
            # 管理者権限で起動した場合でもドロップを受け付ける
            try:
                for m in (WM_DROPFILES, 0x004A, 0x0049):
                    user32.ChangeWindowMessageFilterEx(hwnd, m,
                                                       MSGFLT_ALLOW, None)
            except Exception:
                pass
            return True

        def hook(w):
            try:
                hook_hwnd(w.winfo_id())
            except Exception:
                pass
            for child in w.winfo_children():
                hook(child)

        widget.update_idletasks()
        hook(widget)
        # Tkのトップレベルを包む親ウィンドウにもフックする
        try:
            parent = user32.GetParent(widget.winfo_id())
            while parent:
                hook_hwnd(parent)
                parent = user32.GetParent(parent)
        except Exception:
            pass
        if not old_procs:
            if log:
                log("警告: ドラッグ＆ドロップを有効化できる"
                    "ウィンドウがありませんでした")
            return False
        if log:
            log(f"ドラッグ＆ドロップ有効化: {len(old_procs)}ウィンドウ")
        return True
    except Exception as e:
        if log:
            log(f"ドラッグ＆ドロップ有効化エラー: {e!r}")
        return False


# ---------------------------------------------------------------------------
# GUI
# ---------------------------------------------------------------------------

# poll() 1回で処理するメッセージ数の上限 (大量ログでGUIを固まらせない)
POLL_MAX_MESSAGES = 200


def drain_message_queue(msg_queue, limit=POLL_MAX_MESSAGES):
    """キューから最大 limit 件だけ取り出してリストで返す。
    残りは次回 poll で処理する。"""
    messages = []
    while len(messages) < limit:
        try:
            messages.append(msg_queue.get_nowait())
        except queue.Empty:
            break
    return messages


def close_blocked_message(busy, busy_kind=None):
    """処理中にウィンドウを閉じようとしたときの警告文。
    閉じてよい (処理中でない) 場合は None。
    daemonスレッドを途中で殺すと tools/ の新旧混在 (ロールバック不実行)
    や置き換え途中のファイル破損があり得るため、処理中は終了を拒否する。"""
    if not busy:
        return None
    if busy_kind == "update":
        return ("外部ツールを更新中です。途中で終了すると tools フォルダが"
                "新旧混在になるおそれがあるため、更新が終わるまで"
                "閉じられません。完了後に閉じてください。")
    if busy_kind == "scan":
        return ("対象を走査中です。走査が終わるまで閉じられません。")
    return ("処理中です。途中で終了するとファイルが置き換え途中の状態に"
            "なるおそれがあるため閉じられません。\n"
            "終了したい場合は「中断」を押して、処理が止まってから"
            "閉じてください。")


def conversion_status_text(action, outcome, ok=None, total=None):
    """変換・グレースケール化終了時のステータス文。
    outcome: "done" / "failed" (一部失敗) / "cancelled" / "error"。
    失敗・中断・例外を「完了」と表示しない。"""
    _validate_action(action)
    label = "グレースケール化" if action == ACTION_GRAYSCALE else "変換"
    counts = f" (成功 {ok}/{total}件)" if ok is not None \
        and total is not None else ""
    if outcome == "cancelled":
        return f"{label}を中断しました。{counts}登録は残っています。"
    if outcome == "error":
        return f"{label}中にエラーが発生しました。ログを確認してください。"
    if outcome == "failed":
        return (f"{label}終了 (失敗あり)。{counts}"
                "失敗したファイルはログを確認してください。")
    if action == ACTION_GRAYSCALE:
        return ("グレースケール化完了。登録は残っています。"
                "続けて「変換開始」でJXL化できます。")
    return "変換完了。"


def run_gui(initial_folders=None):
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    cfg = load_config()
    root = tk.Tk()
    root.title(f"無劣化JXL一括変換 v{VERSION}")
    root.geometry("860x710")

    effort_var = tk.StringVar(value=str(cfg["effort"]))
    delete_var = tk.BooleanVar(value=cfg["delete_original"])
    recursive_var = tk.BooleanVar(value=cfg["recursive"])
    larger_var = tk.BooleanVar(value=cfg["skip_if_larger"])
    textpng_var = tk.BooleanVar(value=cfg["transplant_text"])
    phys_var = tk.BooleanVar(value=cfg.get("transplant_phys", True))
    noconfirm_var = tk.BooleanVar(value=cfg["no_confirm"])
    expand_palette_var = tk.BooleanVar(value=cfg["expand_palette"])
    rewrite_refs_var = tk.BooleanVar(value=cfg["rewrite_refs"])
    archive_cleanup_var = tk.BooleanVar(value=cfg["archive_cleanup"])
    discard_unknown_var = tk.BooleanVar(
        value=cfg["discard_unknown_metadata"])
    # 再圧縮形式と圧縮の有無を1つの選択肢にまとめる
    # 用途の限られる組み合わせ (7z/rarの無圧縮、素のrar) は
    # 選択肢から外す。元の形式(無圧縮)で形式維持の無圧縮化は可能
    archive_format_labels = {
        ("same", "normal"): "元の形式",
        ("zip", "normal"): "zip",
        ("7z", "normal"): "7z",
        ("rar", "recovery"): "rar(リカバリーレコード)",
        ("same", "store"): "元の形式(無圧縮)",
        ("zip", "store"): "zip(無圧縮)",
    }
    archive_format_var = tk.StringVar(value=archive_format_labels.get(
        (cfg["archive_format"], cfg["archive_compression"]),
        "元の形式"))

    def archive_format_choice():
        """(archive_format, archive_compression) を返す。"""
        for key, label in archive_format_labels.items():
            if label == archive_format_var.get():
                return key
        return ("same", "normal")
    jobs_auto_label = f"自動 ({resolve_jobs('auto')})"
    jobs_var = tk.StringVar(
        value=jobs_auto_label if cfg["jobs"] == "auto"
        else str(cfg["jobs"]))
    status_var = tk.StringVar(
        value="ファイル/フォルダを登録し、「変換開始」か"
              "「グレースケール化」を押してください。")

    state = {"converter": None, "busy": False, "busy_kind": None}
    msg_queue = queue.Queue()

    # --- 対象フォルダ一覧 ---
    top = ttk.LabelFrame(
        root, text="対象 (フォルダ/ファイル/アーカイブをドラッグ＆ドロップ、複数可)",
        padding=8)
    top.pack(fill="x", padx=8, pady=(8, 0))
    list_frame = ttk.Frame(top)
    list_frame.pack(fill="x")
    target_list = tk.Listbox(list_frame, height=5, selectmode="extended")
    list_scroll = ttk.Scrollbar(list_frame, command=target_list.yview)
    target_list.configure(yscrollcommand=list_scroll.set)
    target_list.pack(side="left", fill="x", expand=True)
    list_scroll.pack(side="right", fill="y")

    def add_targets(paths):
        if state["busy"]:
            # 処理中は対象を変更させない (走査・変換対象との不整合防止)
            status_var.set("処理中は対象を変更できません。"
                           "終わってから登録してください。")
            return
        # / と \ の区切り差・末尾区切り等は同一対象として重複登録しない
        added_paths = dedupe_target_paths(
            paths, existing=target_list.get(0, "end"))
        for p in added_paths:
            target_list.insert("end", p)
        if added_paths:
            status_var.set(f"対象 {target_list.size()}件を登録しました。"
                           "「変換開始」でJXL化、「グレースケール化」で"
                           "同形式のままグレースケール化します。")

    def choose_folder():
        chosen = filedialog.askdirectory()
        if chosen:
            add_targets([chosen])

    def remove_selected():
        for idx in reversed(target_list.curselection()):
            target_list.delete(idx)

    btn_row = ttk.Frame(top)
    btn_row.pack(fill="x", pady=(4, 0))
    add_btn = ttk.Button(btn_row, text="フォルダ追加…",
                         command=choose_folder)
    add_btn.pack(side="left", padx=2)
    remove_btn = ttk.Button(btn_row, text="選択を削除",
                            command=remove_selected)
    remove_btn.pack(side="left", padx=2)
    clear_btn = ttk.Button(btn_row, text="クリア",
                           command=lambda: target_list.delete(0, "end"))
    clear_btn.pack(side="left", padx=2)
    # 処理中は対象編集を無効化するウィジェット (表示名, 通常時のstate)
    target_edit_widgets = [(target_list, "normal"), (add_btn, "normal"),
                           (remove_btn, "normal"), (clear_btn, "normal")]

    # --- オプション ---
    opt = ttk.LabelFrame(root, text="オプション", padding=8)
    opt.pack(fill="x", padx=8, pady=(8, 0))
    option_widgets = []
    # チェックボックスは2列: 左=基本動作、右=移植・特殊系
    for text, var, row, col in (
            ("サブフォルダも含める", recursive_var, 0, 0),
            ("PNGテキストメタデータをJXLへ移植する (XMP+原文保存)",
             textpng_var, 0, 3),
            ("変換成功後に元ファイルを削除する", delete_var, 1, 0),
            ("PNG解像度・時刻等をJXLへ移植する (EXIF+原文保存)",
             phys_var, 1, 3),
            ("JXLが元より大きい場合は変換しない", larger_var, 2, 0),
            ("パレット形式を展開して変換する (番号・色表は保持されない、8→24bit)",
             expand_palette_var, 2, 3),
            ("走査後の確認ダイアログを出さない", noconfirm_var, 3, 0),
            ("アーカイブのトップフォルダ・ゴミを除去する",
             archive_cleanup_var, 3, 3),
            ("テキスト内の画像参照をJXLに書き換える",
             rewrite_refs_var, 4, 0),
            ("未知メタデータを破棄してグレースケール化 (既定は中止)",
             discard_unknown_var, 4, 3)):
        w = ttk.Checkbutton(opt, text=text, variable=var)
        w.grid(row=row, column=col, columnspan=3, sticky="w")
        option_widgets.append((w, "normal"))
    # 選択式は1行にまとめる: 圧縮努力 / 再圧縮形式 / 並列数
    ttk.Label(opt, text="JXL圧縮レベル (effort):").grid(
        row=5, column=0, sticky="e", pady=(4, 0))
    effort_box = ttk.Combobox(opt, textvariable=effort_var,
                              values=["5", "7", "9"], width=5,
                              state="readonly")
    effort_box.grid(row=5, column=1, sticky="w", pady=(4, 0))
    option_widgets.append((effort_box, "readonly"))
    ttk.Label(opt, text="アーカイブ再圧縮形式:").grid(
        row=5, column=2, sticky="e", pady=(4, 0))
    archive_format_box = ttk.Combobox(
        opt, textvariable=archive_format_var,
        values=list(archive_format_labels.values()), width=18,
        state="readonly")
    archive_format_box.grid(row=5, column=3, sticky="w", pady=(4, 0))
    option_widgets.append((archive_format_box, "readonly"))
    ttk.Label(opt, text="並列数:").grid(
        row=5, column=4, sticky="e", pady=(4, 0))
    jobs_box = ttk.Combobox(opt, textvariable=jobs_var,
                            values=["1", "2", "4", jobs_auto_label],
                            width=10, state="readonly")
    jobs_box.grid(row=5, column=5, sticky="w", pady=(4, 0))
    option_widgets.append((jobs_box, "readonly"))
    ttk.Label(opt, text="JXL effort 9は非常に遅い (推奨7)。"
                        "形式を変えると拡張子も変わり元は削除。"
                        "並列数の自動は物理コア数-2 (上限8)。",
              foreground="gray", wraplength=840).grid(
        row=6, column=0, columnspan=6, sticky="nw", pady=(4, 0))

    tool_var = tk.StringVar(value=tool_versions_text(cfg))
    ttk.Label(root, textvariable=tool_var, foreground="gray",
              wraplength=840).pack(fill="x", padx=8, pady=(4, 0))

    # --- ボタン ---
    btns = ttk.Frame(root, padding=8)
    btns.pack(fill="x")
    convert_btn = ttk.Button(btns, text="変換開始")
    grayscale_btn = ttk.Button(btns, text="グレースケール化")
    cancel_btn = ttk.Button(btns, text="中断", state="disabled")
    update_btn = ttk.Button(btns, text="外部ツールを更新")
    convert_btn.pack(side="left", padx=2)
    grayscale_btn.pack(side="left", padx=2)
    cancel_btn.pack(side="left", padx=2)
    update_btn.pack(side="left", padx=12)

    progress = ttk.Progressbar(root, mode="determinate")
    progress.pack(fill="x", padx=8)
    ttk.Label(root, textvariable=status_var).pack(fill="x", padx=8)

    # --- ログ ---
    log_frame = ttk.Frame(root, padding=8)
    log_frame.pack(fill="both", expand=True)
    log_text = tk.Text(log_frame, wrap="none", state="disabled")
    scroll = ttk.Scrollbar(log_frame, command=log_text.yview)
    log_text.configure(yscrollcommand=scroll.set)
    log_text.pack(side="left", fill="both", expand=True)
    scroll.pack(side="right", fill="y")

    def log(msg):
        msg_queue.put(("log", msg))

    def reset_progress():
        # 前回実行の満タン表示を次回へ持ち越さない
        progress.configure(maximum=1, value=0)

    def set_busy(busy, kind=None):
        """kind: "scan" / "convert" / "update" (busy時の処理種別)。
        処理中は対象編集・オプション変更も無効化し、「中断」は
        変換中だけ有効にする (走査・ツール更新は中断できない)。"""
        state["busy"] = busy
        state["busy_kind"] = kind if busy else None
        convert_btn.configure(state="disabled" if busy else "normal")
        grayscale_btn.configure(state="disabled" if busy else "normal")
        cancel_btn.configure(
            state="normal" if busy and kind == "convert" else "disabled")
        update_btn.configure(state="disabled" if busy else "normal")
        for widget, normal_state in target_edit_widgets + option_widgets:
            widget.configure(state="disabled" if busy else normal_state)

    def start_conversion(items, action):
        """走査済み items に対し、選ばれたアクションを開始する。"""
        opts = Options(cjxl=cfg["cjxl"], djxl=cfg["djxl"],
                       dwebp=cfg["dwebp"], webpmux=cfg["webpmux"],
                       jpegtran=cfg.get("jpegtran", ""), cwebp=cfg.get("cwebp", ""),
                       sevenzip=cfg.get("7z", ""), rar=cfg.get("rar", ""),
                       grayscale=(action == ACTION_GRAYSCALE),
                       expand_palette=expand_palette_var.get(),
                       discard_unknown_metadata=discard_unknown_var.get(),
                       effort=int(effort_var.get()),
                       delete_original=delete_var.get(),
                       skip_if_larger=larger_var.get(),
                       transplant_text=textpng_var.get(),
                       transplant_phys=phys_var.get(),
                       archive_format=archive_format_choice()[0],
                       jobs="auto" if jobs_var.get() == jobs_auto_label
                       else int(jobs_var.get()),
                       archive_compression=archive_format_choice()[1],
                       rewrite_refs=rewrite_refs_var.get(),
                       archive_cleanup=archive_cleanup_var.get(),
                       rewrite_roots=tuple(state.get("targets", ())),
                       recursive=recursive_var.get())
        log_path = SCRIPT_DIR / time.strftime("jxl_lossless_converter_%Y%m%d-%H%M%S.log")
        try:
            log_file = open(log_path, "a", encoding="utf-8")
            log(f"ログファイル: {log_path}")
        except OSError as e:
            # 書き込み不可フォルダでもGUIを固まらせず、画面ログのみで続行
            log_file = None
            log(f"警告: ログファイルを作成できません ({e})。"
                "画面表示のみで続行します。")

        log_state = {"file": log_file, "warned": False}

        def file_log(m):
            if log_state["file"] is not None:
                try:
                    log_state["file"].write(m + "\n")
                    log_state["file"].flush()
                except OSError as e:
                    # 無言でログを失わない: 一度だけ画面へ警告する
                    log_state["file"] = None
                    if not log_state["warned"]:
                        log_state["warned"] = True
                        log(f"警告: ログファイルへ書き込めなくなりました "
                            f"({e})。以降は画面表示のみで続行します。")
            log(m)

        def prog(done, total, name):
            msg_queue.put(("progress", (done, total, name)))

        conv = Converter(opts, file_log, prog,
                         status=lambda msg: msg_queue.put(("status", msg)))
        state["converter"] = conv
        reset_progress()
        set_busy(True, "convert")

        def worker():
            outcome, ok, total = "done", None, None
            try:
                ok, total = conv.convert_all(items)
                if conv.cancelled:
                    outcome = "cancelled"
                elif ok < total:
                    outcome = "failed"
            except Exception as e:
                outcome = "error"
                log(f"処理中にエラーが発生しました: {e!r}")
            finally:
                if log_state["file"] is not None:
                    try:
                        log_state["file"].close()
                    except OSError:
                        pass
                msg_queue.put(("converted", (action, outcome, ok, total)))

        threading.Thread(target=worker, daemon=True).start()

    def do_action(action):
        """登録済み対象を走査 → (確認) → 選ばれたアクションを実行する。
        登録は処理後も残す (グレースケール化後にそのまま変換開始できる)。"""
        targets = list(target_list.get(0, "end"))
        state["targets"] = targets
        if not targets:
            messagebox.showerror(
                "エラー", "対象がありません。ファイル/フォルダを"
                "ドラッグ＆ドロップするか、「フォルダ追加」で選んでください。")
            return
        missing = [t for t in targets if not Path(t).exists()]
        if missing:
            messagebox.showerror("エラー",
                                 "見つからない対象があります:\n"
                                 + "\n".join(missing))
            return
        if not cfg["cjxl"] or not cfg["djxl"]:
            messagebox.showerror(
                "エラー", "cjxl / djxl が見つかりません。\n"
                "config.json でパスを指定するか、このツールと同じフォルダに置いてください。")
            return
        # 設定を保存
        cfg.update(effort=int(effort_var.get()),
                   delete_original=delete_var.get(),
                   recursive=recursive_var.get(),
                   skip_if_larger=larger_var.get(),
                   transplant_text=textpng_var.get(),
                       transplant_phys=phys_var.get(),
                   no_confirm=noconfirm_var.get(),
                   expand_palette=expand_palette_var.get(),
                   discard_unknown_metadata=discard_unknown_var.get(),
                   archive_format=archive_format_choice()[0],
                   jobs="auto" if jobs_var.get() == jobs_auto_label
                   else int(jobs_var.get()),
                   archive_compression=archive_format_choice()[1],
                   rewrite_refs=rewrite_refs_var.get(),
                   archive_cleanup=archive_cleanup_var.get())
        if not save_config(cfg):
            log("警告: config.json を保存できませんでした。"
                "設定は今回の実行にのみ反映されます。")

        reset_progress()
        set_busy(True, "scan")
        status_var.set("走査中…")
        log("アクション: " + ("グレースケール化 (同形式で置き換え、JXL化しない)"
                              if action == ACTION_GRAYSCALE
                              else "JXL変換"))
        for t in targets:
            log(f"対象: {t}")

        def worker():
            try:
                items = scan_registered_targets(
                    targets, action, recursive_var.get(),
                    textpng_var.get(),
                    expand_palette=expand_palette_var.get())
            except Exception as e:
                # 走査スレッドの例外でもbusyのまま固まらないよう通知する
                msg_queue.put(("error", f"走査に失敗しました: {e!r}"))
                return
            msg_queue.put(("scanned", (items, action)))

        threading.Thread(target=worker, daemon=True).start()

    def on_scanned(items, action):
        for line in summarize(items):
            log(line)
        for it in items:
            if it.status != "ready":
                log(f"SKIP {it.path}  {it.reason}")
        ready = [i for i in items if i.status == "ready"]
        if not ready and not (rewrite_refs_var.get()
                              and action != ACTION_GRAYSCALE):
            status_var.set("対象がありませんでした。")
            reset_progress()
            set_busy(False)
            return
        if not confirm_registered_action(
                action, ready, no_confirm=noconfirm_var.get(),
                delete_original=delete_var.get(),
                ask=messagebox.askyesno,
                expand_palette=expand_palette_var.get(),
                discard_unknown_metadata=discard_unknown_var.get(),
                archive_format=archive_format_choice()[0]):
            status_var.set("中止しました。登録はそのまま残っています。")
            reset_progress()
            set_busy(False)
            return
        status_var.set(
            f"{'グレースケール化' if action == ACTION_GRAYSCALE else '変換'}中…"
            f" (対象 {len(ready)}件)")
        start_conversion(items, action)

    def do_cancel():
        if state["converter"]:
            state["converter"].cancel()
            status_var.set("中断中… (現在のファイルの処理を止めます)")

    def do_update_tools():
        if not messagebox.askyesno(
                "確認", "cjxl / djxl / jxlinfo / dwebp / webpmux / cwebp / "
                "webpinfo / jpegtran / 7z を公式配布の最新版に"
                "更新します。\n配置先はこのツールの tools フォルダで、"
                "既存のフォルダは触りません。\nよろしいですか?"):
            return
        reset_progress()
        set_busy(True, "update")
        status_var.set("外部ツールを更新中…")

        def worker():
            try:
                paths = update_tools(log)
                msg_queue.put(("tools_updated", paths))
            except Exception as e:
                log(f"更新失敗: {e}")
                msg_queue.put(("tools_updated", None))

        threading.Thread(target=worker, daemon=True).start()

    convert_btn.configure(command=lambda: do_action(ACTION_CONVERT))
    grayscale_btn.configure(command=lambda: do_action(ACTION_GRAYSCALE))
    cancel_btn.configure(command=do_cancel)
    update_btn.configure(command=do_update_tools)

    def poll():
        # 1回で処理する件数を制限し、大量ログでもGUIを固まらせない。
        # 残りは短い間隔で次回 poll が処理する。連続ログはまとめて挿入する。
        messages = drain_message_queue(msg_queue)
        pending_logs = []

        def flush_logs():
            if not pending_logs:
                return
            log_text.configure(state="normal")
            log_text.insert("end", "\n".join(pending_logs) + "\n")
            log_text.see("end")
            log_text.configure(state="disabled")
            pending_logs.clear()

        for kind, payload in messages:
            try:
                if kind == "log":
                    pending_logs.append(payload)
                    continue
                flush_logs()
                if kind == "scanned":
                    on_scanned(*payload)
                elif kind == "status":
                    status_var.set(payload)
                elif kind == "progress":
                    done, total, name = payload
                    progress.configure(maximum=max(1, total), value=done)
                    status_var.set(f"{done}/{total}  {name}")
                elif kind == "tools_updated":
                    if payload:
                        # cwebp/jxlinfo/webpinfo を含む全ツールを即時反映する
                        cfg.update(payload)
                        if not save_config(cfg):
                            log("警告: config.json を保存できませんでした。")
                        tool_var.set(tool_versions_text(cfg))
                        status_var.set("外部ツールを更新しました。")
                    else:
                        status_var.set("外部ツールの更新に失敗しました。")
                    set_busy(False)
                elif kind == "converted":
                    action, outcome, ok, total = payload
                    status_var.set(conversion_status_text(
                        action, outcome, ok, total))
                    state["converter"] = None
                    set_busy(False)
                elif kind == "error":
                    log(payload)
                    status_var.set("エラーが発生しました。ログを確認してください。")
                    state["converter"] = None
                    set_busy(False)
            except Exception as e:
                # どの処理で例外が出てもイベントループを回復させる。
                # 終端メッセージの例外ではbusyを解除するが、処理継続中
                # (log/progress) の例外ではbusyを維持し、閉じる・編集を
                # 許可しない (終端メッセージで解除される)。
                try:
                    pending_logs.clear()
                    log_text.configure(state="normal")
                    log_text.insert("end", f"内部エラー ({kind}): {e!r}\n")
                    log_text.see("end")
                    log_text.configure(state="disabled")
                    status_var.set("エラーが発生しました。ログを確認してください。")
                except Exception:
                    pass
                if kind in ("scanned", "tools_updated", "converted",
                            "error"):
                    state["converter"] = None
                    try:
                        set_busy(False)
                    except Exception:
                        pass
        try:
            flush_logs()
        except Exception:
            pass
        root.after(10 if not msg_queue.empty() else 100, poll)

    def on_close():
        # 処理中 (変換・走査・ツール更新) は終了を拒否する。daemon
        # スレッドを殺すとツール配置のロールバックが走らず tools/ が
        # 新旧混在になったり、置き換え途中で止まったりするため。
        message = close_blocked_message(state["busy"],
                                        state["busy_kind"])
        if message is not None:
            messagebox.showwarning("処理中です", message)
            return
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)

    if initial_folders:
        add_targets(initial_folders)
    poll()
    # ドラッグ＆ドロップ有効化 (全ウィジェット生成後)
    if not enable_windows_drop(root, add_targets, log):
        if sys.platform == "win32":
            log("警告: ドラッグ＆ドロップを有効化できませんでした。"
                "「フォルダ追加」を使ってください。")
    root.mainloop()


def main():
    # cp932コンソールで絵文字等を含むファイル名を出しても落ちないよう、
    # 表せない文字は置換する (ログファイルはUTF-8で原文を保持する)
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except Exception:
            pass
    parser = argparse.ArgumentParser(description="無劣化JXL一括変換 (jxl-lossless-converter)")
    parser.add_argument("folders", nargs="*", default=[],
                        help="対象フォルダ (複数可。--cliなしではGUIに"
                             "登録済み対象として開く)")
    parser.add_argument("--cli", action="store_true",
                        help="CLIモードで実行 (変換オプションを使う場合は"
                             "必須。付け忘れるとエラーになる)")
    parser.add_argument("--scan-only", action="store_true", help="走査のみ")
    # 以下の設定は未指定なら config.json (GUI保存値) を尊重する
    parser.add_argument("--recursive", dest="recursive", action="store_true",
                        default=None, help="サブフォルダも含める")
    parser.add_argument("--no-recursive", dest="recursive",
                        action="store_false", default=None)
    parser.add_argument("--delete", dest="delete_original",
                        action="store_true", default=None,
                        help="検証成功後に元ファイルを削除する")
    parser.add_argument("--no-delete", dest="delete_original",
                        action="store_false", default=None,
                        help="元ファイルを削除しない")
    parser.add_argument("--skip-if-larger", dest="skip_if_larger",
                        action="store_true", default=None,
                        help="JXLが大きくなる場合は変換しない")
    parser.add_argument("--allow-larger", dest="skip_if_larger",
                        action="store_false", default=None,
                        help="JXLが大きくても変換する")
    parser.add_argument("--transplant-text", dest="transplant_text",
                        action="store_true", default=None,
                        help="PNGテキストメタデータを移植する")
    parser.add_argument("--transplant-phys", dest="transplant_phys",
                        action="store_true", default=None,
                        help="PNG解像度(pHYs)をEXIF+原文保存でJXLへ移植する")
    parser.add_argument("--no-transplant-phys", dest="transplant_phys",
                        action="store_false", default=None,
                        help="PNG解像度(pHYs)を移植しない")
    parser.add_argument("--no-transplant-text", dest="transplant_text",
                        action="store_false", default=None,
                        help="PNGテキストメタデータを移植しない (該当PNGはスキップ)")
    parser.add_argument("--extract-text", metavar="FILE.jxl",
                        help="JXLに移植したPNGテキストメタデータを表示")
    parser.add_argument("--restore-png", nargs=2, metavar=("FILE.jxl", "OUT.png"),
                        help="JXLをPNGへ戻し、テキストチャンクも原文復元")
    parser.add_argument("--effort", type=int, choices=[5, 7, 9], default=None,
                        help="圧縮努力 (未指定ならconfig.jsonの設定)")
    parser.add_argument("--expand-palette", dest="expand_palette",
                        action="store_true", default=None,
                        help="パレット形式 (PNG/BMP/TGA) をRGB/RGBAへ"
                             "展開して変換する (パレット番号・色一覧表は"
                             "保持されない。未指定ならconfig.jsonの設定)")
    parser.add_argument("--no-expand-palette", dest="expand_palette",
                        action="store_false", default=None,
                        help="パレット形式をスキップする")
    parser.add_argument("--discard-unknown-metadata",
                        dest="discard_unknown_metadata",
                        action="store_true", default=None,
                        help="グレースケール化で判別できない未知メタデータを"
                             "破棄して進める (破棄内容はログに明示。"
                             "既定は中止して原本保持。未指定ならconfig.jsonの設定)")
    parser.add_argument("--no-discard-unknown-metadata",
                        dest="discard_unknown_metadata",
                        action="store_false", default=None,
                        help="未知メタデータがあればグレースケール化を中止する")
    parser.add_argument("--grayscale", action="store_true",
                        help="対象全件を同形式・同ファイル名のまま"
                             "グレースケール化する (JXL化はしない。"
                             "手動選択用。JPEGは輝度無劣化、その他は"
                             "輝度変換で元に戻せない。.jxl入力も対象)")
    parser.add_argument("--archive-format",
                        choices=["same", "zip", "7z", "rar"],
                        default=None,
                        help="アーカイブ再圧縮形式 (same=元の形式 / zip / "
                             "7z / rar (rarはWinRARのrar.exeが必要)。形式が変わると拡張子も変わり、元の"
                             "アーカイブは削除。未指定ならconfig.jsonの"
                             "設定)")
    parser.add_argument("--jobs", choices=["1", "2", "4", "auto"],
                        default=None,
                        help="並列数 (auto=物理コア数-2、上限8。"
                             "アーカイブは"
                             "常に順次。未指定ならconfig.jsonの設定)")
    parser.add_argument("--archive-compression",
                        choices=["normal", "store", "recovery"], default=None,
                        help="アーカイブ再圧縮時の圧縮 "
                             "(store=無圧縮 / recovery=RARのリカバリーレコード付き。未指定ならconfig.jsonの設定)")
    parser.add_argument("--rewrite-refs", action="store_true",
                        default=None,
                        help="テキスト内の画像参照を、対応するJXLが"
                             "存在する場合に .jxl へ書き換える")
    parser.add_argument("--no-archive-cleanup", action="store_false",
                        dest="archive_cleanup", default=None,
                        help="アーカイブのトップフォルダ・ゴミ除去を"
                             "行わない")
    parser.add_argument("--yes", action="store_true", help="確認を省略")
    parser.add_argument("--update-tools", action="store_true",
                        help="cjxl/djxl/jxlinfo/dwebp/webpmux/cwebp/webpinfo/jpegtran/7z を"
                             "公式配布の最新版に更新")
    args = parser.parse_args()
    # CLI専用オプションを --cli なしで指定したら、黙って無視してGUIを
    # 起動せずエラーにする (フォルダだけの指定はGUIへの登録として有効)。
    # --extract-text / --restore-png / --update-tools は単独実行専用で、
    # 他のオプションやフォルダとの併用もエラーにする。
    standalone = [name for name, used in (
        ("--extract-text", args.extract_text),
        ("--restore-png", args.restore_png),
        ("--update-tools", args.update_tools)) if used]
    if len(standalone) > 1:
        parser.error("同時に指定できません: " + ", ".join(standalone))
    cli_only = cli_only_options_used(args)
    if standalone:
        if cli_only or args.folders or args.cli or args.scan_only:
            parser.error(
                f"{standalone[0]} は単独で指定してください"
                + (f" (併用不可: {', '.join(cli_only)})" if cli_only else ""))
    elif cli_only and not (args.cli or args.scan_only):
        parser.error(
            "CLIオプション (" + ", ".join(cli_only) + ") には --cli が"
            "必要です。GUIで開く場合はフォルダだけを指定してください")
    if args.extract_text:
        try:
            chunks = read_text_uuid_box(Path(args.extract_text))
        except Exception as e:
            _safe_print(f"テキストメタデータを読み出せませんでした: {e}")
            return 1
        if not chunks:
            _safe_print("移植されたテキストメタデータはありません。")
            return 1
        for ctype, data in chunks:
            keyword, text, err = parse_text_chunk_ex(ctype, data)
            if err:
                _safe_print(f"[{ctype}] {keyword}: (解析失敗: {err})")
            else:
                _safe_print(f"[{ctype}] {keyword}: {text}")
        return 0
    if args.restore_png:
        cfg = load_config()
        return restore_png(args.restore_png[0], args.restore_png[1],
                           cfg.get("djxl", ""))
    if args.update_tools:
        try:
            update_tools(_safe_print)
        except Exception as e:
            _safe_print(f"更新失敗: {e}")
            return 1
        return 0
    if args.cli or args.scan_only:
        if not args.folders:
            parser.error("CLIモードではフォルダを指定してください")
        return run_cli(args)
    run_gui(args.folders)
    return 0


if __name__ == "__main__":
    sys.exit(main())
