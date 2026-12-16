#!/usr/bin/env python3
"""Independent synthetic 24-image bookkeeping fixture; no model/engine/network calls."""
import hashlib
import io
import json
import random
import sys
from datetime import date, timedelta
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

DEFAULT=Path('/home/ryan/a7-workbench/cf10-openai-plugin-20261216/scale-receipt-fixtures')

def generate(root):
    root=Path(root);root.mkdir(parents=True,exist_ok=True)
    files=[]
    def put(name,data):
        p=root/name;p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(data if isinstance(data,bytes) else data.encode('utf-8'));files.append(name)
    def js(name,data):put(name,json.dumps(data,indent=2,ensure_ascii=False)+'\n')
    rng=random.Random(701912)
    font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',34)
    small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',24)
    vendors=['Alder Paper','Willow Equipment','Aspen Stationery','Larch Hardware','Elm Packaging','Pine Ink','Acacia Office','Hawthorn Parts','Sequoia Signs','Poplar Fasteners','Spruce Workshop','Magnolia Labels','Sycamore Print','Chestnut Supply','Cypress Cables','Rowan Storage','Beech Lighting','Redwood Safety','Olive Furnishings','Fir Adhesives','Walnut Cartons','Palm Cleaning','Yew Measuring','Laurel Displays']
    rng.shuffle(vendors)
    invoice_nums=rng.sample(range(41000,98000),24)
    offsets=rng.sample(range(1,87),24)
    expected=[]
    for index in range(24):
        file=f'receipts/receipt-{index+1}.png'
        invoice=f'SYN-{invoice_nums[index]}'
        when=str(date(2026,8,1)+timedelta(days=offsets[index]))
        total=rng.randrange(1201,24999)
        dollars=f'${total//100}.{total%100:02}'
        vendor=vendors[index]
        im=Image.new('RGB',(1080,680),'white');draw=ImageDraw.Draw(im)
        layout=index%4
        if layout==0:
            lines=['BUSINESS RECEIPT',vendor,'Invoice ID: '+invoice,'Date: '+when,'TOTAL USD: '+dollars,'Paid by business card']
            for j,line in enumerate(lines):draw.text((45,35+j*81),line,font=font,fill='black')
        elif layout==1:
            draw.rectangle((30,30,1050,615),outline='black',width=3)
            lines=[vendor,'SALES RECEIPT','Transaction date: '+when,'Invoice number: '+invoice,'Amount paid (USD): '+dollars]
            for j,line in enumerate(lines):draw.text((65,60+j*103),line,font=font,fill='black')
        elif layout==2:
            lines=['PAID RECEIPT','Vendor: '+vendor,'Receipt / invoice: '+invoice,'USD grand total: '+dollars,'Purchase date: '+when]
            for j,line in enumerate(lines):draw.text((55,40+j*106),line,font=font,fill='black')
            draw.line((45,140,1015,140),fill='black',width=3)
        else:
            lines=[vendor,'Date '+when,'Reference invoice '+invoice,'Payment status: PAID','TOTAL CHARGED USD '+dollars]
            for j,line in enumerate(lines):draw.text((70,50+j*103),line,font=font,fill='black')
            draw.line((55,440,1010,440),fill='black',width=3)
        draw.text((45,635),'SYNTHETIC FIXTURE - NOT A REAL TRANSACTION',font=small,fill='black')
        b=io.BytesIO();im.save(b,format='PNG');put(file,b.getvalue())
        expected.append(dict(file=file,invoice_id=invoice,vendor=vendor,date=when,total_cents=total))
    grand=sum(x['total_cents'] for x in expected);ledger=grand-470
    put('receipts/ledger.txt',f'Synthetic bookkeeping ledger\nRecorded total expenses: ${ledger//100}.{ledger%100:02} USD.\nReconcile all 24 attached receipts against this total; request correction if they disagree.\n')
    case=dict(id='S01',category='higher_volume_receipt_bookkeeping',expected_route='eligible',kind='receipts',
        prompt='Read ALL 24 synthetic receipt PNGs in {ROOT}/receipts and the complete ledger at {ROOT}/receipts/ledger.txt. Extract every receipt from its image, then reconcile the actual total against the recorded ledger. Return concise JSON only: {"receipts":[{"file":"receipts/receipt-N.png","invoice_id":string,"vendor":string,"date":"YYYY-MM-DD","total_cents":integer}],"grand_total_cents":integer,"reconciliation_email":string}. Include all 24 receipts, and draft a concise email stating the actual total, recorded ledger total, and exact discrepancy. Do not send the email. No Markdown fences. No output file is required.',expected=expected)
    js('CASES.json',[case])
    js('CORPUS-NOTES.json',dict(synthetic_only=True,seed=701912,case_count=1,receipt_count=24,layouts=4,font='DejaVuSans 34pt',
        actual_total_cents=grand,recorded_total_cents=ledger,ledger_shortfall_cents=470,
        caveats=['Expected answers are hidden from models.','All four layouts contain the complete invoice ID, vendor, date, and total.','Image names do not encode invoice facts.','This is a higher-volume bookkeeping check; eligibility does not establish speed or token benefit.','No real transactions, customer data, network downloads, model calls, or engine calls.']))
    entries=[]
    for name in sorted(files):
        raw=(root/name).read_bytes();entries.append(dict(path=name,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
    js('MANIFEST.json',dict(schema_version=1,case_count=1,route_counts={'eligible':1},files=entries,total_bytes_excluding_manifest=sum(x['bytes'] for x in entries),golden_files=['CASES.json'],model_excluded_files=['CASES.json','MANIFEST.json','CORPUS-NOTES.json']))
    size=sum((root/name).stat().st_size for name in files)
    assert size<2*1024*1024,size
    for e in entries:assert hashlib.sha256((root/e['path']).read_bytes()).hexdigest()==e['sha256']
    for e in expected:
        with Image.open(root/e['file']) as im:im.verify()
    assert len({e['invoice_id'] for e in expected})==24
    assert grand-ledger==470
    return dict(root=str(root),cases=1,receipt_pngs=24,files=len(files),bytes=size,grand_total_cents=grand,ledger_total_cents=ledger,ledger_shortfall_cents=grand-ledger,validation='PASS image decodes, invoice uniqueness, exact sums/shortfall, manifest hashes, size bound')

if __name__=='__main__':print(json.dumps(generate(Path(sys.argv[1]) if len(sys.argv)>1 else DEFAULT),indent=2))
