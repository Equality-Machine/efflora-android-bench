from pathlib import Path
p=Path('/opt/signal-avd/signal-author-baseline.avd/config.ini')
lines=p.read_text().splitlines()
values={'hw.ramSize':'3072','hw.keyboard':'yes','disk.dataPartition.size':'4G','hw.lcd.width':'1080','hw.lcd.height':'1920','hw.lcd.density':'420','showDeviceFrame':'no','hw.gpu.enabled':'yes','hw.gpu.mode':'swiftshader_indirect'}
lines=[line for line in lines if line.split('=',1)[0].strip() not in values]
p.write_text('\n'.join(lines)+'\n'+''.join(k+'='+v+'\n' for k,v in values.items()))
