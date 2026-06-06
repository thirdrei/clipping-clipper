#!/usr/bin/env python3
# clipping_clipper.py
#
# Clipping Clipper
# A tiny peak-surgery tool for people who hate killing dynamics.
#
# Not a compressor.
# Not a limiter.
# Not a normalizer.
# Not a loudness maximizer.
#
# It only reduces tiny regions around peaks that exceed the chosen threshold.

import argparse
import math
from pathlib import Path

try:
    import numpy as np
except ImportError:
    raise SystemExit(
        "\n"
        "Error: required package 'numpy' is not installed.\n\n"
        "Please install the required packages with:\n\n"
        "  py -m pip install numpy soundfile\n\n"
        "If you are not using Windows, you can also try:\n\n"
        "  python3 -m pip install numpy soundfile\n"
    )

try:
    import soundfile as sf
except ImportError:
    raise SystemExit(
        "\n"
        "Error: required package 'soundfile' is not installed.\n\n"
        "Please install the required packages with:\n\n"
        "  py -m pip install numpy soundfile\n\n"
        "If you are not using Windows, you can also try:\n\n"
        "  python3 -m pip install numpy soundfile\n"
    )


def db_to_amp(db: float) -> float:
    return 10 ** (db / 20.0)


def gain_db_to_factor(db: float) -> float:
    return 10 ** (db / 20.0)


def amp_to_db(amp: float) -> float:
    if amp <= 0:
        return -999.0
    return 20 * math.log10(amp)


def find_peak_regions(channel: np.ndarray, threshold_amp: float):
    """
    Find contiguous over-threshold regions.
    Returns list of (start_index, end_index, peak_index).
    """
    over = np.abs(channel) > threshold_amp

    if not np.any(over):
        return []

    indices = np.flatnonzero(over)
    regions = []

    start = indices[0]
    prev = indices[0]

    for idx in indices[1:]:
        if idx == prev + 1:
            prev = idx
        else:
            end = prev
            segment = channel[start:end + 1]
            peak_offset = int(np.argmax(np.abs(segment)))
            peak_index = start + peak_offset
            regions.append((start, end, peak_index))

            start = idx
            prev = idx

    end = prev
    segment = channel[start:end + 1]
    peak_offset = int(np.argmax(np.abs(segment)))
    peak_index = start + peak_offset
    regions.append((start, end, peak_index))

    return regions


def merge_windows(windows):
    """
    Merge overlapping edit windows so nearby peaks are treated as one local repair area.
    """
    if not windows:
        return []

    windows = sorted(windows)
    merged = [windows[0]]

    for start, end in windows[1:]:
        last_start, last_end = merged[-1]

        if start <= last_end:
            merged[-1] = (last_start, max(last_end, end))
        else:
            merged.append((start, end))

    return merged


def get_channel_name(channel_index: int, total_channels: int) -> str:
    """
    Return a human-friendly channel name for logging.
    """
    if total_channels == 1:
        return "MONO"

    if total_channels == 2:
        return "LEFT" if channel_index == 0 else "RIGHT"

    return f"CH{channel_index + 1}"


def process_channel(
    channel: np.ndarray,
    sample_rate: int,
    threshold_db: float,
    window_ms: float,
    reduce_db: float,
    max_passes: int,
    channel_name: str,
):
    threshold_amp = db_to_amp(threshold_db)
    reduce_factor = gain_db_to_factor(reduce_db)
    half_window_samples = max(1, int(round(sample_rate * window_ms / 1000.0)))

    processed = channel.copy()
    total_edits = 0

    for pass_num in range(1, max_passes + 1):
        regions = find_peak_regions(processed, threshold_amp)

        if not regions:
            print(
                f"{channel_name}: clear after {pass_num - 1} pass(es), "
                f"{total_edits} edit(s)."
            )
            return processed, total_edits

        windows = []

        for _region_start, _region_end, peak_index in regions:
            start = max(0, peak_index - half_window_samples)
            end = min(len(processed), peak_index + half_window_samples + 1)
            windows.append((start, end))

        windows = merge_windows(windows)

        for start, end in windows:
            processed[start:end] *= reduce_factor

        total_edits += len(windows)

        current_peak = np.max(np.abs(processed))
        current_peak_db = amp_to_db(current_peak)

        print(
            f"{channel_name}: pass {pass_num}, "
            f"regions={len(regions)}, edits={len(windows)}, "
            f"peak={current_peak_db:.2f} dB"
        )

    raise RuntimeError(
        f"{channel_name}: max passes reached. "
        f"Try stronger reduction, e.g. --reduce-db -1.0, "
        f"or check if the file has sustained clipping."
    )


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Clipping Clipper: tiny peak-surgery utility for reducing "
            "over-threshold peaks without compression or limiting."
        )
    )

    parser.add_argument("input", help="Input WAV file")
    parser.add_argument("output", help="Output WAV file")

    parser.add_argument(
        "--threshold",
        type=float,
        default=-1.5,
        help="Maximum allowed peak in dBFS. Default: -1.5",
    )

    parser.add_argument(
        "--window-ms",
        type=float,
        default=0.5,
        help="Edit window before and after peak, in milliseconds. Default: 0.5",
    )

    parser.add_argument(
        "--reduce-db",
        type=float,
        default=-0.5,
        help="Gain reduction applied to each detected window per pass. Default: -0.5",
    )

    parser.add_argument(
        "--max-passes",
        type=int,
        default=50,
        help="Safety limit to avoid infinite loops. Default: 50",
    )

    parser.add_argument(
        "--subtype",
        default=None,
        help=(
            "Output WAV subtype, e.g. PCM_24, PCM_16, FLOAT. "
            "Default: same as input if possible."
        ),
    )

    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        raise SystemExit(
            "\n"
            "Error: input file not found:\n\n"
            f"  {input_path}\n"
        )

    if input_path.resolve() == output_path.resolve():
        raise SystemExit(
            "\n"
            "Error: input and output file paths are the same.\n\n"
            "Please choose a different output file to avoid overwriting the original audio.\n"
        )

    data, sample_rate = sf.read(input_path, always_2d=True)
    info = sf.info(input_path)

    channel_count = data.shape[1]

    print("=== Clipping Clipper ===")
    print()

    if channel_count == 1:
        print("Mono file detected. Processing as one channel.")
    elif channel_count == 2:
        print("Stereo file detected. Processing left and right channels independently.")
    else:
        print(
            f"Warning: {channel_count} channels detected. "
            "Processing all channels independently."
        )

    print()
    print(f"Input: {input_path}")
    print(f"Sample rate: {sample_rate}")
    print(f"Channels: {channel_count}")
    print(f"Threshold: {args.threshold} dBFS")
    print(f"Window: ±{args.window_ms} ms")
    print(f"Reduction per hit: {args.reduce_db} dB")
    print()

    processed = data.copy()

    for ch in range(channel_count):
        channel_name = get_channel_name(ch, channel_count)

        processed[:, ch], _edits = process_channel(
            processed[:, ch],
            sample_rate,
            args.threshold,
            args.window_ms,
            args.reduce_db,
            args.max_passes,
            channel_name,
        )

    final_peak = np.max(np.abs(processed))
    final_peak_db = amp_to_db(final_peak)

    subtype = args.subtype or info.subtype
    sf.write(output_path, processed, sample_rate, subtype=subtype)

    print()
    print(f"Done: {output_path}")
    print(f"Final peak: {final_peak_db:.2f} dBFS")
    print(f"Output subtype: {subtype}")
    print()
    print("Music survived successfully.")


if __name__ == "__main__":
    main()

