"""README-authoritative scope revision. Does not load fits or oracle scores.

The original development corpus is immutable. This versioned manifest reuses
its controlled inputs, retains borderline inputs as a separate limitations
stratum, and replaces the photograph with externally authored graphic inputs.
"""
from pathlib import Path
import json
import urllib.request
import hashlib
from PIL import Image, ImageDraw
import numpy as np
from src.preprocess import preprocess_colors
from src.vectorize import preprocess_image
from tools.development_oos_audit import check_protection, freeze, save, FAMILIES, ROOT
from tools.splice_raster_oracle_audit import sha

OLD=ROOT/'development-out-of-sample'
OUT=ROOT/'development-out-of-sample-scope-v2'
README=Path('README.md')
REVIEW={
    'local-brand-mag':dict(scope='borderline',reason='Full wallpaper, not the isolated logo. Branding sits on a rendered metal plate, with screws, specular highlights, gradients and textured circuit background. Graphic content but dominated by documented metallic/brightness limitations.'),
    'local-brand-pro':dict(scope='borderline',reason='Full wallpaper combines MSI/PRO marks with a perspective metallic nameplate, diagonal carbon-like texture and continuous lighting. Not a clean logo input; known metal/gradient limitations dominate.'),
    'local-photo-a':dict(scope='borderline',reason='Authored abstract raster illustration, not a photograph. Its subject is a luminous orb built mainly from continuous gradients, glow and light mixing, all explicitly limited in README. Keep as limitations evidence, not an ordinary flat-illustration acceptance case.'),
    'local-photo-c':dict(scope='out-of-scope',reason='Landscape photograph with water reflections, sky, mountains, grass and natural lighting; no predominantly authored logo/icon/mascot illustration. Photographs are outside the principal MVP scope.'),
}
OPENMOJI='aeb8bb3a59e2de39c754ac79180c8131c906acea'
TWEMOJI='b6b55fef1e8636b540a6d016a4729ca8cdf2e60b'
SOURCES=(
    dict(id='openmoji-parrot',project='OpenMoji',revision=OPENMOJI,repo='hfg-gmuend/openmoji',path='color/618x618/1F99C.png',license='CC BY-SA 4.0',license_path='LICENSE.txt',features=['flat illustration','curves','small beak and feet','overlapping colour regions'],attribution='OpenMoji - Benedikt Gross, Daniel Utz and The OpenMoji Contributors'),
    dict(id='openmoji-compass',project='OpenMoji',revision=OPENMOJI,repo='hfg-gmuend/openmoji',path='color/618x618/1F9ED.png',license='CC BY-SA 4.0',license_path='LICENSE.txt',features=['icon','circular borders','diagonals','thin details','colour contacts'],attribution='OpenMoji - Benedikt Gross, Daniel Utz and The OpenMoji Contributors'),
    dict(id='twemoji-cat-face',project='Twemoji',revision=TWEMOJI,repo='jdecked/twemoji',path='assets/72x72/1f431.png',license='CC BY 4.0',license_path='LICENSE-GRAPHICS',features=['mascot-like icon','flat colours','eyes','whiskers','small source resolution'],attribution='Twemoji graphics - Twitter and other contributors; maintained by jdecked'),
    dict(id='twemoji-sailboat',project='Twemoji',revision=TWEMOJI,repo='jdecked/twemoji',path='assets/72x72/26f5.png',license='CC BY 4.0',license_path='LICENSE-GRAPHICS',features=['flat illustration','diagonals','thin mast','layered sail and hull','small source resolution'],attribution='Twemoji graphics - Twitter and other contributors; maintained by jdecked'),
)


def source_url(row,path=None):
    return f"https://raw.githubusercontent.com/{row['repo']}/{row['revision']}/{path or row['path']}"


def tree_hashes(root):
    return {str(p):sha(p) for p in root.rglob('*') if p.is_file()}


def input_artifacts(directory):
    allowed=('input.png','prepared.png','input.rgba','reference.svg','reference-1x.png','reference-4x.png','reference-8x.png')
    return {str(directory/p):sha(directory/p) for p in allowed if (directory/p).exists()}


def definition():
    text=README.read_text(encoding='utf-8')
    assert 'Fotografias não fazem parte do escopo principal do MVP.' in text
    assert 'Gradientes, brilhos e efeitos metálicos' in text
    return dict(label='development-out-of-sample',scope_revision=2,
        official_product_definition=dict(path=str(README.resolve()),sha256=sha(README),sections=['opening description','Limitacoes atuais']),
        criteria=dict(in_scope='Predominantly authored logos, icons, mascots or raster illustrations with identifiable shapes; no requirement to be easy or high resolution.',
            borderline='Authored branding/illustration, but texture, gradient, glow or metallic rendering dominates correspondence. Retain separately to describe known limitations.',
            out_of_scope='Predominantly photographic scene, outside principal MVP use. Exclude from revised active set; preserve archive.'),
        original_real_review=REVIEW,new_sources=list(SOURCES),
        reason_for_four_new='Replace the photograph and supplement three borderline entries with four unequivocally in-scope graphics. Do not discard borderline failures or reinterpret their historical results.',
        input_policy='Keep full upstream PNG canvas. Thumbnail max 256, LANCZOS, no enlargement/crop/redraw/phase. Composite source transparency on fixed opaque white before input preparation, matching opaque RGB-reference protocol, not changing any metric.',
        scope_selection_uses='README plus visual input characteristics only; no scores, fitted geometry or oracle outcomes.',
        no_new_fits_or_scores=True,candidate_changes=False,
        independent_of_gate='Different upstream artwork, no protected contour/body/phase/transform reused. PNG byte and prepared RGBA deduplication also checked.',
        sampling_and_candidate_policy='Unchanged; only freeze inputs now. No fitting, subarc selection, ranking or scoring in this tool.',
        intended_primary_counts=dict(controlled=16,external_graphics=4),limitations_only_count=3,
        diversity_caveat='Four graphics from two external icon collections, not four independent artist styles. Includes icons/mascot-like illustrations, not a new logo suite or ideal vector ground truth.')


def download(url,path):
    if path.exists():return
    request=urllib.request.Request(url,headers={'User-Agent':'ChromaPath-scope-audit'})
    with urllib.request.urlopen(request,timeout=30) as response:content=response.read()
    path.write_bytes(content)


def run():
    OUT.mkdir(parents=True,exist_ok=True)
    frozen_old=tree_hashes(OLD)
    freeze(OUT/'original-corpus-before.json',frozen_old)
    prereg=definition();freeze(OUT/'preregistration.json',prereg)
    if (OUT/'corpus-frozen.json').exists():
        data=json.loads((OUT/'corpus-frozen.json').read_text())
        assert all(sha(p)==h for p,h in data['artifacts'].items())
        assert data['preregistration_sha256']==sha(OUT/'preregistration.json')
        assert tree_hashes(OLD)==frozen_old
        check_protection();print('SCOPE V2 already frozen and verified; no regeneration');return
    original=json.loads((OLD/'corpus-frozen.json').read_text())
    cases=[];artifacts={};panels=[]
    for row in original['cases']:
        if 'scene' in row:
            cases.append(dict(**row,scope='in-scope',stratum='primary',reused_frozen_input=True))
        elif REVIEW[row['id']]['scope']=='borderline':
            cases.append(dict(**row,scope='borderline',stratum='limitations-only',scope_reason=REVIEW[row['id']]['reason'],reused_frozen_input=True))
        else:continue
        artifacts.update(input_artifacts(Path(row['directory'])))
    for spec in SOURCES:
        directory=OUT/spec['id'];directory.mkdir(exist_ok=True)
        raw=directory/'upstream.png';download(source_url(spec),raw)
        license_file=directory/'UPSTREAM-LICENSE.txt';download(source_url(spec,spec['license_path']),license_file)
        with Image.open(raw) as im:
            original_size=list(im.size);rgba=im.convert('RGBA')
            rgba.thumbnail((256,256),Image.Resampling.LANCZOS)
            Image.alpha_composite(Image.new('RGBA',rgba.size,(255,255,255,255)),rgba).convert('RGB').save(directory/'input.png')
        prep=preprocess_colors(directory/'input.png',directory/'prepared.png')
        image=preprocess_image(directory/'prepared.png');(directory/'input.rgba').write_bytes(image.tobytes())
        assert np.asarray(Image.open(directory/'prepared.png').convert('RGBA')).tobytes()==image.tobytes()
        row=dict(**spec,scope='in-scope',stratum='primary',directory=str(directory),
            scope_reason='Published flat raster graphic with explicit shapes and palette; no dominant photograph, gradient, glow or metal rendering. Visual inspection required before freezing.',
            source=source_url(spec),source_sha256=sha(raw),source_original_size=original_size,size=list(image.size),
            preprocessing=prep,prepared_sha256=sha(directory/'prepared.png'),rgba_sha256=sha(directory/'input.rgba'),
            unknown_ideal_topology=True,reference_kind='Native prepared RGB raster; no ideal vector topology assumed',reused_frozen_input=False)
        cases.append(row);artifacts.update(input_artifacts(directory));artifacts[str(raw)]=sha(raw);artifacts[str(license_file)]=sha(license_file)
        panel=Image.new('RGB',(300,300),'white')
        with Image.open(directory/'input.png') as im:
            im=im.convert('RGB');panel.paste(im,((300-im.width)//2,30+(256-im.height)//2))
        ImageDraw.Draw(panel).text((8,8),spec['id'],fill='black');panels.append(panel)
        print('INPUT prepared, not scored:',spec['id'],image.size,flush=True)
    board=Image.new('RGB',(600,600),'white')
    for i,panel in enumerate(panels):board.paste(panel,((i%2)*300,(i//2)*300))
    board.save(OUT/'new-inputs-preview.png')
    # Stage one: freeze only after the main agent has visually checked this preview.
    save(OUT/'inputs-validated-pending-visual-freeze.json',dict(label='development-out-of-sample',scope_revision=2,
        cases=cases,artifacts=artifacts,preregistration_sha256=sha(OUT/'preregistration.json'),
        official_readme_sha256=sha(README),excluded_from_active_set=['local-photo-c'],
        original_corpus_unchanged=tree_hashes(OLD)==frozen_old,
        no_new_fits_or_scores=True,protection=check_protection()))
    assert tree_hashes(OLD)==frozen_old
    print('INPUT VALIDATION ready for visual inspection, NOT yet frozen',flush=True)


def finalize():
    """Explicit second stage, invoked only after manual input-only inspection."""
    data=json.loads((OUT/'inputs-validated-pending-visual-freeze.json').read_text())
    assert tree_hashes(OLD)==json.loads((OUT/'original-corpus-before.json').read_text())
    assert sha(README)==data['official_readme_sha256']
    assert all(sha(p)==h for p,h in data['artifacts'].items())
    protected_hashes={sha(p) for f in FAMILIES for p in (ROOT/f).rglob('*') if p.name in ('input.rgba','prepared.png','input.png')}
    rgba=[sha(Path(r['directory'])/'input.rgba') for r in data['cases']]
    assert len(set(rgba))==len(rgba)
    assert all(h not in protected_hashes for h in rgba)
    for r in data['cases']:
        assert sha(Path(r['directory'])/'prepared.png') not in protected_hashes
    data.update(visual_input_inspection_complete=True,input_duplicates=0,
        primary_ids=[r['id'] for r in data['cases'] if r['stratum']=='primary'],
        limitations_only_ids=[r['id'] for r in data['cases'] if r['stratum']=='limitations-only'],
        no_new_fits_or_scores=True,protection=check_protection())
    assert len(data['primary_ids'])==20 and len(data['limitations_only_ids'])==3
    freeze(OUT/'corpus-frozen.json',data)
    print('SCOPE V2 FROZEN: 16 controlled + 4 in-scope external graphics; 3 separate borderline inputs; no scores')


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--freeze-after-visual-review',action='store_true')
    a=p.parse_args();finalize() if a.freeze_after_visual_review else run()
