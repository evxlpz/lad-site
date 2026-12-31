import re,os
old=open('/home/claude/povtor/app.html').read()
def cut(a,b): i=old.index(a); return old[i:old.index(b,i)]
rd=cut("// ——— читання файлів","$('nogo').onclick")
idb=cut("const idb=()=>","$('forget').onclick")
key=cut("async function check(k)","$('rate').value=U.rate")
# нове: незакриті звернення, згода, Нова пошта
def r(a,b):
    global rd
    assert a in rd,a[:70]; rd=rd.replace(a,b,1)
r("'Статус',[[","'Статус',[["); r("/(телефон|тел|phone|моб).*(клієнт|клиент|покуп|замовн|customer|гост)","/(телефон|тел|phone|моб).*(клієнт|клиент|покуп|замовн|customer|гост|одержув|отримув|получат)")
r("[/отримувач|получател|recipient|shipping name/i,3]","[/отримувач|одержувач|получател|recipient|shipping name/i,6]"); r("[/ціна|цена|price|тариф/i,4]]","[/ціна|цена|price|тариф/i,4],[/накладен|контроль оплати|післяплат/i,6],[/оцін|оголош|объявл/i,3]]")
r("[/товар|послуг|услуг|номенкл","[/опис відпр|вміст|содержим/i,7],[/товар|послуг|услуг|номенкл")
rd=rd.replace("|ваг|вес|опис|посил","|ваг|вес|опис тов|посил",1)
r(" ['st','Статус'"," ['ok','Згода на повідомлення',[[/згод|соглас|consent|accepts|opt.?in|розсил|рассыл/i,9]],null],\n ['st','Статус'")
r("f[3].test(c))return 0","f[3]&&f[3].test(c))return 0"); rd=rd.replace("[3].test(x)&&!(k==='date'","[3].test(x)&&!(k==='date'")
r("bad=/скас","lead=/дума|прорах|просч|кошик|корзин|не ?оплач|очіку\\S* оплат|ожида\\S* оплат|unpaid|pending|abandon|не домов|зник|пропав|заявк|^лід|lead|пропозиц|перегов|цікав|интерес/i,L=[],bad=/скас")
r("if(bad.test(String(at(r,'st')))){cn++;continue}","const sv=String(at(r,'st')??''),okv=mp.ok>=0?/^\\s*(так|да|yes|true|1|є|\\+|згод|subscribed)/i.test(String(at(r,'ok')??'')):null;if(lead.test(sv)){L.push({c,t,p:String(at(r,'prod')??'').trim(),s:num(at(r,'sum')),name,phone:ph.length>=9?'+'+(ph.length===9?'380'+ph:ph.length===10&&ph[0]==='0'?'38'+ph:ph):ml,ok:okv});continue}if(bad.test(sv)){cn++;continue}")
r("name,phone:ph.length>=9?'+'","name,ok:okv,phone:ph.length>=9?'+'"); r("return{o,sk,cn}}","return{o,sk,cn,L}}")
# перша згадка okv — у рядку o.push
app=open('app.js').read().replace('/*READ*/',rd).replace('/*IDB*/',idb.replace("'povtor'","'pryvid'")).replace('/*KEY*/',key)
html=open('head.html').read()+'<script>'+open('core.js').read()+'</script>\n<script>'+open('biz.js').read()+'</script>\n<script>\n{\n'+app+'\n}\n</script>\n</body></html>'
os.makedirs('out',exist_ok=True);open('out/index.html','w').write(html);print(len(html))
