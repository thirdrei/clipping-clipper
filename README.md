# Clipping Clipper

A tiny command-line peak-surgery tool for WAV files.

Not a compressor.
Not a limiter.
Not a normalizer.
Not a loudness maximizer.

Clipping Clipper only reduces very small regions around peaks that exceed a chosen dBFS threshold.

It was created for people who want to preserve dynamics, transients, live feel, and rock edge, while still removing dangerous digital clipping.

---

## What It Does

Clipping Clipper scans a WAV file channel by channel.

When it finds a peak above the chosen threshold, it lowers only a tiny window around that peak.

By default:

* threshold: -1.5 dBFS
* repair window: peak ± 0.5 ms
* gain reduction per pass: -0.5 dB

It then scans again and repeats the process until no peaks exceed the threshold.

---

## Why Not Just Use a Limiter?

Because limiters and compressors can flatten the energy of a mix.

Clipping Clipper is designed for cases where the mix already sounds right, but some peaks are too dangerous or too close to clipping.

The idea is:

> Fix the accident.
> Do not rewrite the performance.

---

## Processing Logic

1. Set the maximum allowed dBFS threshold.
2. Process each channel independently.
3. Detect peaks above the threshold.
4. For each peak, apply gain reduction to a small window around it.
5. Continue scanning until the end of the channel.
6. Re-scan the same channel from the beginning.
7. If any peaks still exceed the threshold, repeat.
8. Once the channel is clean, process the next channel.
9. Once all channels are clean, write the output WAV.

Each channel is processed independently.

This avoids reducing another channel unnecessarily when only one side contains a problematic peak.

---

## Installation

Install Python first.

Then install the required packages:

```bash
pip install numpy soundfile
```

On Windows:

```bash
py -m pip install numpy soundfile
```

If these packages are not installed, Clipping Clipper will show the install command when you run it.

---

## Basic Usage

```bash
python clipping_clipper.py input.wav output.wav
```

Windows example:

```bash
py clipping_clipper.py test.wav test_fixed.wav
```

---

## Recommended Rock / Live Mix Setting

```bash
py clipping_clipper.py input.wav output.wav --threshold -1.5 --window-ms 0.5 --reduce-db -0.5
```

---

## Conservative Setting

```bash
py clipping_clipper.py input.wav output.wav --threshold -1.5 --window-ms 0.5 --reduce-db -0.25
```

---

## Ultra Gentle Setting

```bash
py clipping_clipper.py input.wav output.wav --threshold -1.5 --window-ms 0.5 --reduce-db -0.1
```

This may require more passes, but can preserve transient feel even more gently.

---

## Output

The tool prints processing information such as:

```text
LEFT: pass 1, regions=544, edits=446, peak=-0.71 dB
LEFT: pass 2, regions=251, edits=212, peak=-1.21 dB
LEFT: clear after 7 pass(es), 857 edit(s).

RIGHT: pass 1, regions=731, edits=589, peak=-0.95 dB
RIGHT: clear after 8 pass(es), 1179 edit(s).

Done: output.wav
Final peak: -1.50 dBFS
Output subtype: PCM_24

Music survived successfully.
```

---

## Best Used For

* rock mixes
* live-feel vocals
* transient-heavy mixes
* orchestral recordings
* dynamic mixes where limiting kills the feel
* manual clipping cleanup automation

---

## Not Designed For

* loudness maximization
* mastering for maximum volume
* fixing badly distorted audio
* removing sustained clipping
* replacing real mix decisions

If a whole section is too loud, fix the mix or automation first.

Clipping Clipper is for peak surgery, not musical balance.

---

## 中文說明

Clipping Clipper 是一個針對 WAV 檔案的簡單 peak surgery 工具。它不是壓縮器、不是 limiter、不是 normalizer，也不是用來把音量推大的 mastering 工具。

它的用途很單純：當一個 mix 本身已經聽起來不錯，只是有少量瞬間 peak 超過指定 dBFS 門檻，甚至接近或造成 digital clipping 時，Clipping Clipper 會只針對那些超標 peak 附近極短的區域作音量修正，而不是處理整條音軌。

## 基本概念

一般 limiter 或 compressor 會根據整體訊號反應，有機會影響 transient、動態、力度感和現場感。

Clipping Clipper 的設計方向則相反：如果問題只出現在極少量瞬間 peak，就只修那些 peak 附近的位置。

簡單來說：

> 只修意外，不重寫演奏。

它比較適合用於以下情況：

* mix 整體已經平衡
* 動態和 transient 想盡量保留
* 只有少量 peak 太危險或超標
* 不想因為幾個 peak 而令整首歌被 limiter 壓扁
* rock、live feel、人聲、鼓、弦樂、管弦等需要保留自然起伏的素材

它不適合用於：

* loudness maximization
* 修復嚴重爆音或長時間 clipping
* 代替真正的 mix automation
* 處理整段音量過大的問題
* 取代 mastering 判斷

如果整段副歌、整個鼓組或整條人聲本身太大聲，應該先回到 mix 或 automation 處理。Clipping Clipper 只適合處理零散、短暫、局部的 peak 問題。

## 處理流程

Clipping Clipper 會逐個 channel 處理 WAV 檔案。Mono 檔會處理唯一一條 channel；Stereo 檔會分別處理 Left 和 Right；多聲道檔案亦會逐條 channel 獨立處理。

基本流程如下：

1. 讀入 WAV 檔案。
2. 設定最高允許 peak，例如 -1.5 dBFS。
3. 逐條 channel 掃描音訊。
4. 找出所有超過門檻的 sample 區域。
5. 每個連續超標區域會被視為一個 peak region。
6. 在每個 peak region 內找出真正最高的 peak index。
7. 以該 peak 為中心，建立一個很短的處理 window。
8. 預設 window 為 peak 前後各 0.5 ms。
9. 如果多個 window 重疊，會先合併成一個較大的局部修正區域。
10. 對每個 window 套用少量 gain reduction。
11. 預設每次 reduction 為 -0.5 dB。
12. 完成一次 pass 後，重新掃描同一條 channel。
13. 如果仍有 peak 超過門檻，就再做下一次 pass。
14. 直到該 channel 沒有任何 peak 超過門檻。
15. 處理下一條 channel。
16. 所有 channel 完成後，輸出新的 WAV 檔案。

## 預設設定

預設參數如下：

```bash
--threshold -1.5
--window-ms 0.5
--reduce-db -0.5
--max-passes 50
```

意思是：

* 最高允許 peak：-1.5 dBFS
* 每個 peak 前後各處理 0.5 ms
* 每次 pass 對該 window 降低 0.5 dB
* 最多重覆 50 次，避免遇到嚴重 clipping 時無限循環

## 使用範例

基本用法：

```bash
py clipping_clipper.py input.wav output.wav
```

推薦的 rock / live mix 設定：

```bash
py clipping_clipper.py input.wav output.wav --threshold -1.5 --window-ms 0.5 --reduce-db -0.5
```

較保守設定：

```bash
py clipping_clipper.py input.wav output.wav --threshold -1.5 --window-ms 0.5 --reduce-db -0.25
```

更溫和設定：

```bash
py clipping_clipper.py input.wav output.wav --threshold -1.5 --window-ms 0.5 --reduce-db -0.1
```

`--reduce-db` 越細，處理越溫和，但可能需要更多 pass。

## 實際用途建議

建議先將 mix 輸出成 WAV，再用 Clipping Clipper 處理，然後用 DAW 或 loudness meter 檢查處理前後的 peak、波形和聽感。

它特別適合用於「已經聽起來對，但有幾個 peak 太衝」的情況。例如：

* 鼓 transient 偶然超標
* vocal 某幾個 consonant 或爆發位過峰
* live recording 某些瞬間太近 clipping
* rock mix 想保留衝擊力，但又想避免 digital clipping
* orchestral 或 dynamic mix 不想被 limiter 明顯壓平

## 注意事項

Clipping Clipper 不會判斷音樂性，也不會自動令 mix 變好聽。它只是一個非常窄用途的工具：局部降低超標 peak。

如果檔案本身已經有明顯失真，或者有長時間 sustained clipping，它不能真正修復那些失真，只能降低音量。這種情況應該回到原本 mix、recording gain staging 或 automation 處理。

簡單總結：

> 如果 99.8% 的 mix 已經正確，不應該為了 0.2% 的 peak 懲罰整首歌。
> Clipping Clipper 的用途，就是只處理那 0.2%。
