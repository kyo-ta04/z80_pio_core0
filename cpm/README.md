# CP/M用Z80/8080コード

* cbios.asm: BIOSソースファイル。
  + 64kCP/M用
  + A: IBM片面単密度ディスク(256KB)、B: 650KBディスク、J: 256KB RAMディスク
  + B:はHI-TECH C等の650KBイメージ(665600byte)用。`xw b`で書き込む
  + J:はSRAM上のRAMディスク。起動時にE5hで初期化され、電源OFFで消える
* build_cbios.py: cbios.asmのアセンブルとA:イメージへの差し替え
  + `python3 build_cbios.py --patch`でcbios.bin生成とcpm22-1a.dsk更新
* xr.z80 / xs.z80: XMODEM受信/送信(CON:使用、mengstr/xmodem80、MIT)
  + アセンブルして`XR ファイル名`で受信、`XS ファイル名`で送信。
    CP/M側から直接ファイル転送できる
* format.asm: フロッピーフォーマットコマンド
  + 8080アセンブラ記述。旧B:ジオメトリ専用のため、650KB化したB:では
    ジオメトリ不一致で拒否される(J:は起動時に初期化済み)
* cpm22-1a.dsk: 本CBIOSイメージに入れ替えたディスクイメージ(256256byte)
  + モニタコマンド、`xw a cpm22-1a.dsk`でXMODEM送信(CRCにチェックして下さい)でドライブAに書き込めます。
  + B:パーティション拡大で配置が変わるため、ファーム更新後はA:とB:の
    両イメージを書き直すこと
