import pymupdf
from gen import TPL
t=pymupdf.open(TPL); W,H=t[0].rect.width,t[0].rect.height
al=pymupdf.open()
def put(p,m):
    a=pymupdf.open(m+'_.pdf'); assert len(a)==1; w=a[0].rect.width; r=pymupdf.Rect(0,0,w,H); p.show_pdf_page(r,a,0,clip=r)
for m in('art','print','foil'):
    o=pymupdf.open(); p=o.new_page(width=W,height=H); put(p,m); o.save(m+'F.pdf',garbage=4,deflate=True)
    put(al.new_page(width=W,height=H),m)
al.save('canva.pdf',garbage=4,deflate=True)
o=pymupdf.open(); p=o.new_page(width=W,height=H); put(p,'art'); p.show_pdf_page(p.rect,t,0); p.get_pixmap(dpi=200).save('overlay.png')
