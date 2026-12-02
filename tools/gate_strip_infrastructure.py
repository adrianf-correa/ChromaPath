"""Exact native-footprint integration in bounded bands, never a new metric."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import numpy as np
from tools import frozen_oracle_final_gate as gate
from tools.splice_raster_sampling_audit import integrate_cells, sampling_svg, comparisons
from tools.splice_raster_stability_audit import mse, rankings

OUT=gate.audit.ROOT/'frozen-oracle-equivalent-gate'
RENDER=Path('tools/render_gate_strips.cjs')
SAMPLE_IDS=('tips-96-phase0.5','thin-neck-192-phase0.5','seam-384-phase0','arcs-192-phase0','triple-junction-192-phase0.5','Mickey_Mouse')


def integrate_bands(image,scale,width,height,phase,padding=1,native_rows=64):
    if scale<1 or int(scale)!=scale or min(phase)<0 or max(phase)>=1 or native_rows<1:
        raise ValueError('Integral positive scale, rows, and phase in [0,1) required')
    if image.shape!=(height*scale+2*padding,width*scale+2*padding,3):
        raise ValueError('Viewport size does not match the registered grid')
    fx,fy=phase;xstop=padding+width*scale
    output=np.empty((height,width,3),dtype=np.float64)
    for y0 in range(0,height,native_rows):
        count=min(native_rows,height-y0);top=padding+y0*scale
        rows=image[top:top+count*scale+int(fy!=0)]
        columns=rows[:,padding:xstop].reshape(len(rows),width,scale,3).sum(axis=2,dtype=np.float64)
        if fx:
            columns+=fx*(rows[:,padding+scale:xstop+scale:scale].astype(np.float64)-rows[:,padding:xstop:scale].astype(np.float64))
        columns/=scale
        integrated=columns[:count*scale].reshape(count,scale,width,3).sum(axis=1,dtype=np.float64)
        if fy:integrated+=fy*(columns[scale:count*scale+1:scale]-columns[:count*scale:scale])
        output[y0:y0+count]=integrated/scale
    return output


def render_jobs(directory,name,jobs):
    directory.mkdir(parents=True,exist_ok=True);manifest=directory/f'{name}-jobs.json'
    gate.audit.save(manifest,dict(jobs=jobs))
    proc=subprocess.run([gate.audit.NODE,str(RENDER),str(manifest)],check=True,capture_output=True,text=True)
    result=json.loads(proc.stdout)
    frozen=json.loads(gate.FROZEN.read_text());assert result['versions']==frozen['renderer_versions']
    return result


def integrated_render(svg,directory,scale,phase,padding,width,height,tag):
    # Owned scratch raw frame only; no original/corpus artifact is removed.
    with tempfile.TemporaryDirectory(prefix='raw-strip-',dir=directory) as scratch:
        raw=Path(scratch)/'canvas.rgb'
        rendered=render_jobs(Path(scratch),'render',[dict(input=str(svg.resolve()),output=str(raw.resolve()),scale=scale,format='raw',stripRows=64*scale)])
        rec=rendered['records'][0];shape=(height*scale+2*padding,width*scale+2*padding,3)
        assert (rec['height'],rec['width'],3)==shape
        pixels=np.memmap(raw,dtype=np.uint8,mode='r',shape=shape)
        integrated=integrate_bands(pixels,scale,width,height,phase,padding)
        digest=gate.audit.sha(raw)
        del pixels
    destination=directory/f'{tag}-native.npy';np.save(destination,integrated)
    return integrated,dict(raw_rgb_sha256=digest,raw_shape=list(shape),raw_bytes=rec['bytes'],
        native_sha256=gate.audit.sha(destination),native_path=str(destination),
        renderer_peak_rss_observed_bytes=rendered['peakRSSObservedBytes'],strip_high_rows=64*scale,native_band_rows=64)


def diagnosis():
    # Cause/source established by read-only inspection before this tool was added.
    state=gate.verify();OUT.mkdir(parents=True,exist_ok=True)
    rows=json.loads((gate.OUT/'corpus-frozen.json').read_text())['cases'];records=[]
    for row in rows:
        if row['maximum_sampling_pixels']<=100000000:continue
        w,h=row['size'];dims={}
        for pad in (0,1,3):
            x,y=w*8+pad*2,h*8+pad*2;pixels=x*y
            dims[str(pad)]=dict(width=x,height=y,pixels=pixels,rgb_u8_bytes=pixels*3,rgba_cairo_bytes=pixels*4,
                full_rgb_float64_bytes=pixels*24,native_float64_bytes=w*h*24,
                integration_band_rgb_bytes=(64*8+1)*x*3,integration_column_band_float64_bytes=(64*8+1)*w*24)
        records.append(dict(id=row['id'],native_size=[w,h],eight_x=dims,limit_pixels=100000000,
            component='sharp::OpenInput, sharp/src/common.cc:613-615; libvips header dimensions',
            stage='Input/header validation before pixel-output pipeline, PNG storage and Python integration',
            memory_note='Minimum explicit buffer estimates, not measured aggregate RSS; guard is based on pixel count, not available RAM'))
    report=dict(cases=records,preservation=state,old_failure=json.loads((gate.OUT/'renderer-limit-proof.json').read_text()),
        proposal='Same full canvas SVG loader; downstream output bands to raw file; memory-mapped exact native integration bands. Remove header pixel guard only in versioned gate infrastructure, no sampling/metric/candidate change.',
        source_sha256={str(p):gate.audit.sha(p) for p in (RENDER,Path(__file__))})
    gate.audit.save(OUT/'infrastructure-diagnosis.json',report)
    print('DIAGNOSED',len(records),'header guard failures',flush=True)


def prove():
    gate.verify();directory=OUT/'equivalence';directory.mkdir(parents=True,exist_ok=True)
    rows={r['id']:r for r in json.loads((gate.OUT/'corpus-frozen.json').read_text())['cases']};records=[]
    for case in SAMPLE_IDS:
        row=rows[case];old=Path(row['directory']);d=directory/case;d.mkdir(exist_ok=True)
        checkpoint=d/'equivalence.json'
        if checkpoint.exists():records.append(json.loads(checkpoint.read_text()));continue
        fit=json.loads((old/'candidate-fit.json').read_text());previous=json.loads((old/'gate-status.json').read_text())
        prepared=gate.audit.rgb(old/'prepared.png');width,height=row['size'];native_records=[];realizations=[]
        for real in previous['realizations']:
            s=real['scale'];phase=tuple(real['phase']);pad=real['padding'];scores={}
            for name in fit['candidates']:
                tag=f'{name}-grid-{s}-{phase[0]}-{phase[1]}-{pad}'
                svg=old/f'{tag}.svg';png=old/f'{tag}.png';expected_rgb=gate.audit.rgb(png)
                expected=integrate_cells(expected_rgb,s,width,height,phase,pad)
                actual,meta=integrated_render(svg,d,s,phase,pad,width,height,tag)
                expected_hash=hashlib.sha256(expected_rgb.tobytes()).hexdigest()
                assert meta['raw_rgb_sha256']==expected_hash,('Raster differs',case,name,s,phase,pad)
                assert np.array_equal(expected,actual),('Integrated pixels differ',case,name,s,phase,pad)
                score=mse(prepared,actual);assert score==real['scores'][name],('Score differs',case,name,s,phase,pad)
                scores[name]=score
                native_records.append(dict(candidate=name,scale=s,phase=list(phase),padding=pad,
                    raw_pixels_exact=True,integrated_exact=True,mse_exact=True,mse=score,**meta))
            assert rankings(scores)==real['ranking']
            realizations.append(dict(scale=s,phase=list(phase),padding=pad,scores=scores,ranking=rankings(scores)))
        paired=comparisons(realizations,fit['candidates']);assert paired==previous['comparisons']
        decision=paired['paired_dominant_candidate'] or 'normal';assert decision==previous['winner']
        record=dict(id=case,candidates=fit['candidates'],realizations=len(realizations),candidate_render_comparisons=len(native_records),
            exact_raster_and_native_and_mse_and_paired_and_ranking=True,winner=decision,
            fallback=paired['paired_dominant_candidate'] is None,samples=native_records)
        gate.audit.save(checkpoint,record);records.append(record)
        print('EXACT EQUIVALENCE',case,len(native_records),'candidate realizations',flush=True)
    report=dict(status='EXACT equivalence on representative original-passing sample',cases=records,
        native_max_error=0,rgb_pixel_difference=0,mse_max_error=0,paired_max_error=0,
        rankings_and_stability_and_fallback_unchanged=True,
        infrastructure_sha256={str(p):gate.audit.sha(p) for p in (RENDER,Path(__file__))},preservation=gate.verify())
    gate.audit.save(OUT/'equivalence-proof.json',report)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=('diagnose','prove'));a=p.parse_args()
    diagnosis() if a.stage=='diagnose' else prove()
