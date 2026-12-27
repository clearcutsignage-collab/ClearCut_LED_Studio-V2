# ClearCut LED Studio (starter build, not yet run or hardware-tested)

## Run (Windows, Python 3.11+)
    py -m venv .venv
    .venv\Scripts\activate
    pip install PySide6 numpy ezdxf opencv-python pyinstaller
    python main_ui.py

## Build the .exe
    pyinstaller --noconfirm --windowed --name ClearCutLEDStudio --collect-all ezdxf main_ui.py
Output: dist\ClearCutLEDStudio\ (copy the whole folder).

## Use
1. Import any DXF: each named group, or else each layer, is a port (1 to 8). Ports sort by name/number;
   use Move port up to renumber. Points and small circles give exact counts and follow file order.
   Lines and curves give an estimate from the pitch you enter; type the true count if it differs.
   Saving the DXF again reloads it. Hidden layers are ignored; convert text to curves first.
2. Check the IN marker and use Reverse to match your wiring. For letters, draw paths in wiring order.
3. Edit clips per track. duration 0 = runs to the end; later rows override earlier ones.

## WARNINGS
- T-1000S has ONE data output: wire Port 2's data in after Port 1's last LED (keep power and ground suitably sized).
- The .led binary layout is unverified. Calibrate with a LedEdit 2014 sample made for the same
  controller type (T-1000S), chip (WS2811) and pixel count. Make solid red, green and blue samples
  and compare them in the hex view to find header length, stride, slots and frame-count field.
- The calibrator handles a fixed header plus uniform frames. Bit-packed, gamma-remapped or
  checksummed files need a new packer in exporter_t1000s.py.
- Test on a spare strip from the SD card before installing. FPS is set on export frames; the controller's speed setting also affects playback.
- Effects may jump at the loop point; adjust Seconds or offset.

## Calibrating T-1000S and T-8000 (neither format is verified)
1. In LedEdit, select the exact controller and chip, with the same port LED counts as your sign.
2. Export three short effects: solid red, solid green, solid blue. Note the frame count.
3. Pick the controller in the toolbar, then File > Analyze .led > Calibrate. Compare the three in the
   hex view: bytes that never change are header; the repeating block length is the stride.
4. T-1000S: slots = 1 if pixels follow each other. T-8000: slots = 8 if the eight ports are interleaved.
5. Lock, export, and test on spare strip. If it fails, the file uses a layout this packer can't write.
