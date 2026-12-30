"""Install only original extension data into a separate Farsight game tree."""
from pathlib import Path
import sys,re
root=Path(sys.argv[1]).resolve()
assert root.name=='Project Alice Farsight' and (root/'v2game.exe').exists()
text={}
dec=[]
mods=[]
def mod(key,title,body):
 text[key]=title
 mods.append(key+' = { '+body+' }')
def decision(key,title,desc,potential,allow,effect):
 text[key+'_title']=title
 text[key+'_desc']=desc
 dec.append(f"""{key} = {{
 potential = {{ ai = no {potential} }}
 allow = {{ {allow} }}
 effect = {{ {effect} }}
 ai_will_do = {{ factor = 0 }}
}}""")
def mood(group,x):
 return 'any_pop = { limit = { type = '+group+' } militancy = '+str(x)+' }'
def bonus(key,days):
 return 'add_country_modifier = { name = '+key+' duration = '+str(days)+' }'
mod('fs_debate','立法冷却期（两年）','icon = 1')
cool='NOT = { has_country_modifier = fs_debate }'
shock=bonus('fs_debate',730)
decision('fs_union','承认工人组织','承认受监管的工会，缓解工人与劳工的不满。资本家激进度增加。','civilized = no trade_unions = no_trade_unions','public_meetings = yes_meeting war = no '+cool,'political_reform = state_controlled '+shock+' '+mood('craftsmen',-1)+' '+mood('labourers',-1)+' '+mood('capitalists',1))
mod('fs_schools','地方学堂经费','education_efficiency_modifier = 0.15')
mod('fs_college','大学研究经费','research_points_modifier = 0.12')
decision('fs_open','准许公开集会','开放集会，为后续改革争取公众支持。贵族激进度上升，工人激进度下降。','civilized = no public_meetings = no_meeting','war = no '+cool,shock+' political_reform = yes_meeting '+mood('aristocrats',1.5)+mood('craftsmen',-1))
decision('fs_press','放宽报刊审查','从官办报刊过渡到审查出版。增加社会讨论，缓和教员的不满。','civilized = no press_rights = state_press','public_meetings = yes_meeting war = no '+cool,shock+' political_reform = censored_press '+mood('clergymen',-1)+mood('aristocrats',0.5))
# Beneficiary, opposing bloc and its occupation-specific petition threshold.
blocs=[
 ('clerks','clergymen',0.005,'职员','教士'),
 ('bureaucrats','aristocrats',0.01,'官僚','地主'),
 ('farmers','aristocrats',0.35,'农民','地主'),
 ('capitalists','aristocrats',0.001,'资本家','地主'),
 ('craftsmen','aristocrats',0.03,'工人','地主'),
 ('craftsmen','aristocrats',0.05,'工人','地主'),
 ('clerks','aristocrats',0.01,'职员','地主')]
for i,(group,option,title,cost,affected) in enumerate([
 ('education_reform','yes_education_reform','颁布新学制',2500,'clergymen'),
 ('admin_reform','yes_admin_reform','整顿地方行政',4000,'bureaucrats'),
 ('land_reform','yes_land_reform','推行土地改革',5000,'aristocrats'),
 ('finance_reform','yes_finance_reform','统一税收制度',6000,'aristocrats'),
 ('transport_improv','yes_transport_improv','颁布交通建设法',7500,'capitalists'),
 ('pre_indust','yes_pre_indust','推行实业法',9000,'aristocrats'),
 ('finance_reform','finance_reform_two','设立现代银行制度',12000,'aristocrats')]):
 beneficiary,affected,share,yes,no=blocs[i]
 current='yes_finance_reform' if i==6 else 'no_'+group
 gate='civilized = no '+group+' = '+current
 if i==6: gate+=' admin_reform = yes_admin_reform'
 if i==5: gate+=' transport_improv = yes_transport_improv'
 for deal in [False,True]:
  price=cost*(2 if deal else 1)
  support='upper_house = { ideology = conservative value = 0.3 }' if deal else 'public_meetings = yes_meeting OR = { '+beneficiary+' = '+str(share)+' upper_house = { ideology = liberal value = 0.2 } }'
  if not deal and i in (3,5,6):
   support+=' NOT = { press_rights = state_press }'
  condition=f'war = no NOT = {{ has_country_modifier = fs_debate }} money = {price} '+support
  impact=0.25 if deal else 2
  effect=f'treasury = -{price} economic_reform = {option} '+mood(affected,impact)+' '+mood(beneficiary,-1.0)
  decision('fs_'+str(i)+str(int(deal)),title+('（补偿协商）' if deal else '（公开立法）'),f'拨款 {price}，{yes}激进度降低1，{no}激进度增加 {impact}，另计原有意识形态反应。新法磨合两年，期间暂停下一项专项立法。'+('保守派须占上议院三成。' if deal else f'需要开放集会，并争取两成自由派或由占人口{share:.1%}的{yes}联署。')+('另须放宽报刊审查。' if not deal and i in (3,5,6) else ''),gate,condition,effect)
decision('fs_prim','扩充地方学堂','拨款三千，未来五年教育效率提高15%，识字率依人口教育机制逐渐增长。','NOT = { has_country_modifier = fs_schools }','money = 3000','treasury = -3000 '+bonus('fs_schools',1825))
decision('fs_uni','资助大学研究','拨款一万，未来五年研究点加成12%。','NOT = { has_country_modifier = fs_college }','money = 10000 literacy = 0.1','treasury = -10000 '+bonus('fs_college',1825))
out='political_decisions = {\n'+'\n'.join(dec)+'\n}\n'
out=out.replace('}any_pop','} any_pop')
assert out.count('{')==out.count('}')
(root/'decisions/farsight.txt').write_text(out,encoding='ascii')
p=root/'common/event_modifiers.txt'
mark=b'# FARSIGHT BEGIN'
p.write_bytes(p.read_bytes().split(mark)[0].rstrip()+b'\n'+mark+b'\n'+('\n'.join(mods)+'\n').encode())
(root/'assets/localisation/zh-CN/farsight.csv').write_text(''.join(k+';'+v+'\n' for k,v in text.items()),encoding='utf8')
p=root/'common/defines.lua'
b=p.read_bytes()
for k,v in [('MIL_TO_JOIN_REBEL','8'),('MIL_TO_JOIN_RISING','9'),('MIL_TO_AUTORISE','9.8'),('RESEARCH_POINTS_ON_CONQUER_MULT','0')]:
 b,n=re.subn(rb'('+k.encode()+rb'\s*=\s*)[\d.]+',rb'\g<1>'+v.encode(),b)
 assert n==1
p.write_bytes(b)
p=root/'common/issues.txt'
base=Path(sys.argv[2])/'common/issues.txt'
s=base.read_bytes().decode('latin1')
s=re.sub(r'research_points_on_conquer\s*=\s*0\.25','research_points_on_conquer = 0',s)
def end(s,i):
 depth=0
 for m in re.finditer(r'#[^\n]*|[{}]',s[i:]):
  if m[0].startswith('#'):continue
  depth+=1 if m[0]=='{' else -1
  if depth==0:return i+m.end()
 raise ValueError('missing closing brace')
matches=list(re.finditer(r'\btechnology_cost\s*=',s))
assert len(matches)==16
for m in reversed(matches):
 pos=s.index('on_execute',m.start())
 j=s.index('{',pos)
 k=end(s,j)
 part=s[j:k]
 e=part.index('{',part.index('effect'))
 body=part[e+1:end(part,e)-1]
 if 'trigger' in part[:e]:
  t=part.index('{',part.index('trigger'))
  body='if = { limit = '+part[t:end(part,t)]+' '+body+' }'
 s=s[:j]+'{ effect = { '+shock+' '+body+' } }'+s[k:]
 s=s[:m.start()]+'allow = { '+cool+' }\r\n\t\t\t'+s[m.start():]
assert s.count('has_country_modifier = fs_debate')==16 and s.count('name = fs_debate')==16
s=s.encode('latin1')
p.write_bytes(s)
print(f'{len(dec)} decisions, {len(text)} translations, {len(matches)} shared cooldowns')

