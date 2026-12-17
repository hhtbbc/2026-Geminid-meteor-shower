"""Measure the position marker in the user's PNG, using the unmarked embedded JPEG and fixed RAW star solution."""
from artsearch import *
from meteorpsf import stellar_psf
from skyconfirm import rd
def marker():
    pn=Path('../参考与定位/辐射点位置.png')
    u=cv.imread(str(pn))
    with tf.TiffFile('raw/DSC08845.ARW') as f:
        pos,sz=[int(np.ravel(f.pages[0].tags.valueof(i))[0]) for i in (513,514)]
    with open('raw/DSC08845.ARW','rb') as f:
        f.seek(pos);jpeg=f.read(sz)
    assert jpeg==Path('seed/8845ex.jpg').read_bytes()
    orig=cv.imdecode(np.frombuffer(jpeg,'u1'),cv.IMREAD_COLOR)
    assert orig.shape==u.shape==(1080,1616,3)
    diff=(orig!=u).any(2);assert not diff[319:].any()
    b,g,r=cv.split(u)
    nch,labels,stats,cent=cv.connectedComponentsWithStats(np.uint8((r>220)&(b>135)&(g<140)))
    imarks=[i for i in range(1,nch) if stats[i][2] in (9,35) and stats[i][2]==stats[i][3]]
    assert len(imarks)==2 and np.allclose(cent[imarks],mp,atol=.002)
    R=np.array([W,H])/[1616,1080]
    pixel=(mp[0]+.5)*R-.5
    p=a_jpeg['pairs']
    out=dict(file=pn.name,sha256=sha(pn),embedded_jpeg_matches=float(1-diff.mean()),embedded_jpeg_sha256=sha('seed/8845ex.jpg'),
        marker_checked_xy=cent[imarks].tolist(),marker_xywh_area=stats[imarks].tolist(),size_reference=[1616,1080],
        size_full=[int(W),int(H)],pixel_center_scaled_xy=pixel.tolist(),star_transfer_xy=C.tolist(),reference_vector=A.tolist(),
        origin='Top left pixel center (0,0), x to right, y down',measured_source_radiant_deg=rd(A0[None,:])[0].tolist(),
        common_group_rotation_deg=float(np.degrees(ANG)),group_rotation_no_roll=R0.as_matrix().tolist(),
        stellar_matched=len(p),stellar_test=int(sum(p[:,7]==0)),test_median_preview_px=float(np.median(p[p[:,7]==0,6])))
    Path('../参考与定位/定位.json').write_text(json.dumps(out,indent=2,ensure_ascii=False))
    np.savetxt('../参考与定位/预览图恒星实测.csv',p,fmt=['%d','%.6f','%.6f','%.2f','%.3f','%.3f','%.4f','%d'],delimiter=',',header='HIP,RA_deg,Dec_deg,Vmag,x_preview,y_preview,residual_px,used_in_fit_1_yes',comments='')
    print(json.dumps(out,ensure_ascii=False))
def psf_all():
    out={}
    for id in EVENTS:
        n,sg,d,z=stellar_psf(id)
        t=np.load('cache/trace'+id+'.npz')
        x=t['soft']@REC709
        p=x.sum(1)/x.sum()
        orig=np.sqrt(((np.arange(len(p))-len(p)//2)**2*p).sum())
        out[id]=dict(sample=n,source_psf=sg,radius=d,cen=z,source_norm_sigma=float(orig))
        print(id,n,round(sg,3),round(orig,2))
    Path('cache/observed_psf.json').write_text(json.dumps(out,indent=2))
if __name__=='__main__':
    marker()
    psf_all()

