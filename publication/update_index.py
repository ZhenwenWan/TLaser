"""Update only TLaser's existing card in the Pages portfolio index."""
import argparse
from pathlib import Path
import re


def update(site_root):
    path=Path(site_root)/"index.html"
    text=path.read_text(encoding="utf-8")
    pattern=r'<!-- Project 1\.5: TLaser -->[\s\S]*?(?=<!-- Project[^>]*-->)'
    matches=list(re.finditer(pattern,text))
    if len(matches)!=1:
        raise ValueError("Expected exactly one existing TLaser portfolio card")
    match=matches[0]
    card=match.group()
    card=card.replace('TLaser (Digital Twin)','TLaser (TLaser3D + TLaser1D)')
    description='TLaser contains two local web apps: TLaser3D retains coupled longitudinal 1D and transverse 2D laser modeling; TLaser1D adds a five-layer 1D semiconductor laser with transport, thermal and cavity-photon coupling. Simulator, guarded PINN, LIV calibration and simulator-in-the-loop inverse design are accompanied by numerical evidence and explicit reduced-model limits.'
    card,count=re.subn(r'<p class="project-desc">[\s\S]*?</p>',f'<p class="project-desc">{description}</p>',card)
    if count!=1:
        raise ValueError("Expected one TLaser card description")
    card=card.replace('Real-Time Sync','Inverse Design')
    card=card.replace('src="calibration_fit.svg" alt="TLaser Calibration Fit"','src="TLaser1D_overview.png" alt="TLaser1D five-layer laser simulation"')
    path.write_text(text[:match.start()]+card+text[match.end():],encoding="utf-8")
    print("Updated only the TLaser portfolio card; all other projects and global styles retained.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site-root",type=Path,required=True)
    update(parser.parse_args().site_root)
