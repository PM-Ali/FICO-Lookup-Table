import os
p = os.path.join(r'C:\Users\AliKhan\Lookup Table', 'authoring-matching-strategy-v1.html')
f = open(p, 'w', encoding='utf-8')
f.write(open(os.path.join(r'C:\Users\AliKhan\Lookup Table', 'p1.html'),'r',encoding='utf-8').read())
f.write(open(os.path.join(r'C:\Users\AliKhan\Lookup Table', 'p2.html'),'r',encoding='utf-8').read())
f.write(open(os.path.join(r'C:\Users\AliKhan\Lookup Table', 'p3.html'),'r',encoding='utf-8').read())
f.close()
print(f'Done: {os.path.getsize(p)} bytes')
