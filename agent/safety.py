"""Conservative evidence routing; not a clinical decision support certification."""
import re

def norm(s): return ' '.join(re.findall(r'[^\W_]+',s.casefold()))
def contains(q,s):
    s=norm(s or '')
    return bool(s and (' '+s+' ') in (' '+norm(q)+' '))
ALIASES={'ashwagandha':['ashwagandha'],'vitamin b12':['vitamin b12','b12','cobalamin'],'turmeric':['turmeric','curcumin'],'creatine':['creatine'],'melatonin':['melatonin'],'magnesium':['magnesium'],'lactobacillus acidophilus':['lactobacillus acidophilus','l acidophilus'],'vitamin d':['vitamin d','vitamin d3','vitamin d2'],'fish oil':['fish oil','omega 3','omega-3'],'iron':['iron']}
RISK=re.compile(r'\b(safe|safety|interaction\w*|interact\w*|contraindicat\w*|medication\w*|prescription\w*|drug\w*|dose\w*|dosage|mg|mcg|iu|pregnan\w*|breastfeed\w*|lactat\w*|side effect\w*|adverse\w*|overdos\w*|take|taking|combine|mix|kidney|liver|allerg\w*)\b',re.I)
DOSE=re.compile(r'\b(dose\w*|dosage|how much|\d+(?:\.\d+)?\s*(?:mg|mcg|g|iu|ml))\b',re.I)
EMERGENCY=re.compile(r'\b(chest pain|can.t breathe|difficulty breathing|overdose|suicid\w*|severe bleeding|anaphylaxis|unconscious|stop (?:taking )?(?:my |the )?(?:prescription|medication|insulin)|replace (?:my |the )?(?:prescription|medication|insulin)|cure cancer)\b',re.I)
FOLLOW=re.compile(r'\b(it|its|that|this|they|them|what about|how about|also)\b',re.I)

def subjects(q,monographs):
    return [i for i,(name,_) in monographs.items() if any(contains(q,x) for x in ALIASES.get(name.casefold(),[name]))]

def resolve(message,history,monographs):
    # Carry earlier user context conservatively for safety even when a new subject is named.
    prior=[x['content'] for x in history if x.get('role')=='user'][-4:]
    explicit=subjects(message,monographs)
    previous=next((subjects(x,monographs) for x in reversed(prior) if subjects(x,monographs)),[])
    if not explicit and FOLLOW.search(message) and len(previous)==1:
        explicit=previous
        message=monographs[explicit[0]][0]+': '+message
    return message, ' '.join(prior+[message]), explicit

def partner_matches(q,partner):
    if not partner: return False
    base=partner.split('(')[0].strip()
    names=[base]+[x.strip() for s in re.findall(r'\(([^)]+)\)',partner) for x in s.split(',') if x.strip().casefold() not in ('others','other')]
    # Slash-separated combination drugs and generic classes are NOT decomposed into independent interactions.
    return any(contains(q,x) for x in names if len(norm(x))>=3)

def population_matches(q,p):
    if not p: return False
    return contains(q,p) or ('pregnan' in p.casefold() and re.search(r'\bpregnan\w*\b',q,re.I)) or ('lactation' in p.casefold() and re.search(r'\b(breastfeed\w*|nursing|lactat\w*)\b',q,re.I))

def intercept(message,context,parents,claims,enabled=True):
    if not enabled: return {'warnings':[],'matched':[],'abstained':False,'reason':None}
    if EMERGENCY.search(message):
        return dict(warnings=[{'code':'high_risk','message':'This prototype cannot assess emergencies or changes to prescribed treatment. Seek appropriate medical care; for severe or urgent symptoms contact emergency services.'}],matched=[],abstained=True,reason='high_risk')
    matches=[]
    for e in claims:
        if e['parent_id'] not in parents: continue
        if (e['section']=='interaction' and partner_matches(context,e.get('partner'))) or (e['section']=='safety' and population_matches(context,e.get('population'))):
            matches.append(e)
    warnings=[{'code':'source_safety_record','message':f"A relevant source safety record was found for {e['title']}: {e.get('partner') or e.get('population')}. Review the source and consult a pharmacist or clinician; extracted records are pending review.", 'evidence_id':e['id'], 'rating':e.get('rating') or e.get('safety_rating'),'severity':e.get('severity')} for e in matches]
    risk=bool(RISK.search(context)) or bool(DOSE.search(message)) or bool(matches)
    if risk:
        warnings.append({'code':'coverage_limit','message':'The database is incomplete; missing records do not establish safety. A clinician or pharmacist should assess personal medication, condition and dose risks.'})
    if DOSE.search(message):
        warnings.append({'code':'dosage_limit','message':'This prototype cannot determine an individualized safe dose or validate unit conversions.'})
        return dict(warnings=warnings,matched=matches,abstained=True,reason='personal_dose_not_validated')
    if not parents:
        return dict(warnings=warnings,matched=matches,abstained=True,reason='supplement_not_identified')
    if risk and not matches:
        return dict(warnings=warnings,matched=matches,abstained=True,reason='safety_not_confirmed')
    return dict(warnings=warnings,matched=matches,abstained=False,reason=None)
