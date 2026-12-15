"""子进程：把输入音频转换成指定歌手音色，输出 m4a。

用法：python voice_worker.py --voice tomori --input in.m4a --output out.m4a

RVC 音色流程（separate=true 时）：
  歌曲 → Demucs 分离人声/伴奏 → RVC 只转换人声 → 与伴奏重新混合 → m4a
这样伴奏不会被 RVC 弄糊，翻唱质量明显好于整歌直接转换。
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ.setdefault("TORCH_HOME", str(HERE / ".torch_home"))

import voice as voice_mod

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def run_ffmpeg(args: list[str]) -> None:
    proc = subprocess.run(["ffmpeg", "-y", "-v", "error", *args], capture_output=True, creationflags=NO_WINDOW)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.decode("utf-8", errors="replace")[-400:])


def dsp_convert(v: dict, src: str, dst: str) -> None:
    factor = float(v.get("factor", 1.24))
    # asetrate 同时抬音高与共振峰（小黄人/花栗鼠感），atempo 把时长拉回原速
    run_ffmpeg([
        "-i", src, "-vn",
        "-af", f"aresample=44100,asetrate=44100*{factor:.4f},aresample=44100,atempo={1.0 / factor:.5f}",
        "-c:a", "aac", "-b:a", "256k", dst,
    ])


def separate_vocals(src: str, work: Path) -> tuple[Path, Path]:
    """Return (vocals.wav, no_vocals.wav) using Demucs htdemucs."""
    wav_in = work / "input.wav"
    run_ffmpeg(["-i", src, "-vn", "-ac", "2", "-ar", "44100", "-c:a", "pcm_s16le", str(wav_in)])
    sep_dir = work / "sep"
    cmd = [sys.executable, "-m", "demucs", "--two-stems=vocals", "-n", "htdemucs", "-o", str(sep_dir), str(wav_in)]
    print("[demucs] separating vocals …", flush=True)
    proc = subprocess.run(cmd, capture_output=True, creationflags=NO_WINDOW)
    base = sep_dir / "htdemucs" / "input"
    vocal = base / "vocals.wav"
    inst = base / "no_vocals.wav"
    if proc.returncode != 0 or not vocal.is_file() or not inst.is_file():
        err = proc.stderr.decode("utf-8", errors="replace").strip().splitlines()
        raise RuntimeError("demucs 失败：" + (err[-1] if err else f"exit {proc.returncode}"))
    return vocal, inst


def rvc_convert(v: dict, src: str, dst: str) -> None:
    import torch

    # torch >= 2.6 defaults weights_only=True; the HuBERT/RVC checkpoints are
    # trusted local files and need the old unpickling behaviour.
    _orig_load = torch.load

    def _torch_load(*args, **kwargs):
        kwargs.setdefault("weights_only", False)
        return _orig_load(*args, **kwargs)

    torch.load = _torch_load

    # faiss on Windows opens files through the ANSI API, so a non-ASCII path
    # (C:\Users\星莹\…) silently fails. Fall back to reading the bytes in Python.
    try:
        import faiss
        import numpy as np

        _orig_read_index = faiss.read_index

        def _read_index(path, *args, **kwargs):
            try:
                return _orig_read_index(path, *args, **kwargs)
            except Exception:
                with open(path, "rb") as fh:
                    return faiss.deserialize_index(np.frombuffer(fh.read(), dtype=np.uint8))

        faiss.read_index = _read_index
    except Exception:
        pass

    from rvc_python.infer import RVCInference

    device = "cuda:0" if torch.cuda.is_available() else "cpu:0"
    print(f"[rvc] device={device} cuda_available={torch.cuda.is_available()}", flush=True)
    rvc = RVCInference(models_dir=str(voice_mod.VOICES_DIR), device=device)
    model_path = str(voice_mod.VOICES_DIR / v["model"])
    index_path = str(voice_mod.VOICES_DIR / v["index"]) if v.get("index") else ""
    rvc.load_model(model_path, version=v.get("version", "v2"), index_path=index_path)
    rvc.set_params(
        f0up_key=int(v.get("pitch", 0)),
        f0method=v.get("f0method", "rmvpe"),
        index_rate=float(v.get("index_rate", 0.55)),
        filter_radius=3,
        resample_sr=0,
        rms_mix_rate=float(v.get("rms_mix_rate", 0.25)),
        protect=float(v.get("protect", 0.33)),
    )
    tmp_dir = HERE / ".voice_tmp"
    tmp_dir.mkdir(exist_ok=True)
    work = tmp_dir / uuid.uuid4().hex
    work.mkdir(parents=True, exist_ok=True)
    conv_wav = work / "converted.wav"
    try:
        vocal_path = Path(src)
        inst_path = None
        if v.get("separate"):
            try:
                vocal_path, inst_path = separate_vocals(src, work)
                print("[demucs] vocals separated", flush=True)
            except Exception as exc:  # noqa: BLE001
                print(f"[demucs] separation unavailable, fallback to full mix: {exc}", file=sys.stderr, flush=True)
                vocal_path = Path(src)
                inst_path = None
        print("[rvc] converting vocals …", flush=True)
        rvc.infer_file(str(vocal_path), str(conv_wav))
        if inst_path is not None:
            print("[mix] mixing converted vocals + original instrumental …", flush=True)
            try:
                run_ffmpeg([
                    "-i", str(conv_wav), "-i", str(inst_path),
                    "-filter_complex",
                    "[0:a]aresample=44100,aformat=channel_layouts=stereo[a0];"
                    "[1:a]aresample=44100,aformat=channel_layouts=stereo[a1];"
                    "[a0][a1]amix=inputs=2:duration=longest:normalize=0",
                    "-vn", "-ar", "44100", "-ac", "2", "-c:a", "aac", "-b:a", "256k", dst,
                ])
                print("[mix] done", flush=True)
                return
            except Exception as exc:  # noqa: BLE001
                print(f"[mix] failed, exporting vocals only: {exc}", file=sys.stderr, flush=True)
        run_ffmpeg(["-i", str(conv_wav), "-vn", "-ar", "44100", "-c:a", "aac", "-b:a", "256k", dst])
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--voice", required=True)
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    v = voice_mod.voice_by_id(args.voice)
    if v is None or v.get("type") == "original":
        raise SystemExit("未知歌手音色")
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    if v["type"] == "rvc":
        rvc_convert(v, args.input, str(out))
    else:
        dsp_convert(v, args.input, str(out))
    print("DONE", out)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001
        print("ERROR:", exc, file=sys.stderr)
        raise SystemExit(1)
