# CP/M用Z80/8080コード

* cbios.asm: BIOSソースファイル。
  + 64kCP/M用
  + A: IBM片面単密度ディスク(256KB)、B:/C: 650KBディスク、J: 256KB RAMディスク
  + B:はHI-TECH C等の650KBイメージ(665600byte)用。`xw b`で書き込む
  + C:はB:と同じ650KB。空イメージcpm22_650k_blank.dskを`xw c`で書き込む
  + J:はSRAM上のRAMディスク。起動時にE5hで初期化され、電源OFFで消える
* build_cbios.py: cbios.asmのアセンブルとA:イメージへの差し替え
  + `python3 build_cbios.py --patch`でcbios.bin生成とcpm22-1a.dsk更新
* xr.z80 / xs.z80: XMODEM受信/送信(CON:使用、mengstr/xmodem80、MIT)
  + アセンブルして`XR ファイル名`で受信、`XS ファイル名`で送信。
    CP/M側から直接ファイル転送できる
* FORMAT.ASM / FORMAT.COM: ディレクトリ初期化コマンド V0.2
  + 8080アセンブラ記述。`FORMAT B:` / `FORMAT C:`で650KBドライブ対応
    (ジオメトリ検証付き。J:は起動時に初期化済み)
  + 再アセンブルは`python3 build_format.py`
* cpm22-1a.dsk: 本CBIOSイメージに入れ替えたディスクイメージ(256256byte)
  + モニタコマンド、`xw a cpm22-1a.dsk`でXMODEM送信(CRCにチェックして下さい)でドライブAに書き込めます。
  + パーティション配置が変わるため、ファーム更新後はA:/B:/C:の
    全イメージを書き直すこと
