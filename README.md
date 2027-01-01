# z80_pio_core0: Z80 + RP2350 で CP/M を

実Z80のバスをRP2350で受けてCP/M 2.2を動かす、tendai22さんの
z80_pio_core0のフォークです。対象はRP2350A(Waveshare RP2350-Zero)。

## インストール手順

githubリポジトリのダウンロードから、ビルド、ファーム焼き込み、TeraTermとの接続、ディスクイメージの書き込み、CP/M起動までの手順を示しています。

[INSTALL.md](doc/INSTALL.md)

## このフォークでの変更(devlop_1)

* RP2350 sysclk 360MHz(コア電圧1.3V)、Z80クロック10MHz
  (sysclk 400MHz/Z80 11MHzでも動作確認。余裕を見て360/10MHz)
* Bドライブを650KBに拡大し、HI-TECH C Z80 v3.09のイメージ
  (`cpm/cpm22_htc_650k_B.dsk`)を入れた。モニタの`xw b`で書き込む
* CドライブをB:と同じ650KBで増設。空イメージ
  `cpm/cpm22_650k_blank.dsk`をモニタの`xw c`で書き込む
  (パーティション配置が変わるため、ファーム更新後はA/B/C全イメージの
  書き直しが必要)
* Jドライブに256KB RAMディスク(SRAM上、起動時に初期化、電源OFFで消える)
  を追加。作業はJ:で行い、B:のコンパイラでビルドする使い方を想定
  (ENVIRONはJ:に置き、`HITECH=B:`、`TEMP=J:`)
* CBIOS Ver.0.3: ドライブ別DPB(A: IBM 3740 / B:/C: 650KB / J: RAM)。
  再アセンブルは`cpm/build_cbios.py --patch`
* XMODEM送受信`cpm/xr.z80` / `cpm/xs.z80`(mengstr/xmodem80、MIT)を追加。
  CP/M上でアセンブル(SLR Z80ASMで確認)して`XR ファイル名`で受信、
  `XS ファイル名`で送信できる。TeraTermとの間で送受信確認済み
* FORMAT V0.2(`cpm/FORMAT.ASM` / `cpm/FORMAT.COM`): `FORMAT B:` /
  `FORMAT C:`で650KBドライブのディレクトリを初期化できる
* ビルド済みファームウェア`z80_pio_core0.uf2`をリポジトリルートに置いた。
  BOOTSELでマウントしてコピーすれば焼き込める(A/B/Cイメージは別途`xw`で書く)
* 第三者ソフトウェアの帰属は[NOTICE.md](NOTICE.md)参照
