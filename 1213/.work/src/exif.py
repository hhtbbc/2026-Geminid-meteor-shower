import tifffile,glob,os,json
from pathlib import Path
exif={}
for p in sorted(glob.glob('raw/*.ARW')):
    with tifffile.TiffFile(p) as f:
        def val(c,alt=None): return f.pages[0].tags.valueof(c,alt)
        e=val(34665)
        d=dict(FileName=Path(p).name,Model=val(272),Orientation=int(val(274)),GPS=bool(val(34853)))
        d.update({k:e.get(k) for k in 'LensModel DateTimeOriginal SubsecTimeOriginal OffsetTimeOriginal ExposureTime ISOSpeedRatings FNumber FocalLength PixelXDimension PixelYDimension'.split()})
        print(*d.values())
        b=f.pages[0].pages[0]
        d['sensor']=b.shape
        d['compression']=int(b.compression)
        d['bps']=int(b.bitspersample)
        name=Path(p).stem[-4:]
        exif[name]=d
        with open(p,'rb') as a:
            a.seek(val(513)[0]);Path(f'inspect/{name}ex.jpg').write_bytes(a.read(val(514)[0]))
print('raw',[(k,exif[k]['sensor'],exif[k]['bps'],exif[k]['compression']) for k in ['8235','8796']])
json.dump(exif,open('cache/exif.json','w'),indent=2)
