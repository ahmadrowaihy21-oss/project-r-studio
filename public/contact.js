import {hubServices} from './hub-services.js';
import {setupReactor} from './reactor.js';
const copy={
 ar:{skip:'انتقل إلى المحتوى',services:'خدماتنا',contact:'تواصل معنا',headline:'فكرتك القادمة.',highlight:'نبنيها معك.',intro:'من موقع يعرّف بأعمالك إلى تطبيق أو نظام يديرها. نصمّم ونطوّر حلولًا رقمية تبدأ من احتياجك وتكبر مع طموحك.',start:'ابدأ مشروعك معنا',explore:'استكشف خدماتنا',sceneName:'نواة ROWAIHY MIND التفاعلية',sceneHelp:'اسحب أفقيًا أو استخدم مفتاحي السهمين لاستكشاف النواة.',outputs:'ماذا تستلم؟',offer:'ما الذي نبنيه لك؟',servicesTitle:'خدمات تناسب خطوتك القادمة.',servicesIntro:'اختر الخدمة الأقرب لاحتياجك. وإن لم تتضح الفكرة بعد، نساعدك في تحديد البداية.',choose:'اطلب هذه الخدمة',formTitle:'لنتحدث عن مشروعك.',formIntro:'شاركنا بيانات التواصل والخدمة التي تحتاجها. نراجع طلبك ونتواصل معك لمناقشة التفاصيل والخطوة التالية.',note:'لا تحتاج إلى مواصفات مكتملة. فكرة مختصرة تكفي لنبدأ الحديث.',checking:'جارٍ التحقق من استقبال الطلبات…',preview:'نسخة للمراجعة — استقبال الطلبات غير مفعّل بعد. يمكنك تجربة النموذج ببيانات اصطناعية.',offline:'تعذّر التحقق من استقبال الطلبات. يمكنك مراجعة النموذج، لكن الإرسال غير متاح الآن.',serviceLabel:'الخدمة المطلوبة *',nameLabel:'الاسم *',phoneLabel:'رقم الجوال *',emailLabel:'البريد الإلكتروني *',briefLabel:'نبذة عن طلبك (اختياري)',consent:'أوافق على استخدام بياناتي للتواصل معي بشأن هذا الطلب.',privacy:'تُرسل بياناتك وطلبك إلى فريق PROJECT R STUDIO للتواصل معك ومتابعة طلبك، ونرسل رسالة تأكيد إلى بريدك الإلكتروني. يُرجى عدم إدخال بيانات حساسة.',review:'مراجعة الطلب',required:'* حقول مطلوبة · الطلب بداية للتواصل ولا يترتب عليه دفع.',successTitle:'شكرًا لك، تم إرسال طلبك بنجاح.',successText:'أُرسل طلبك وبيانات التواصل إلى فريقنا. سنراجع التفاصيل ونتواصل معك قريبًا.',confirmationText:'أرسلنا رسالة تأكيد إلى بريدك الإلكتروني.',receipt:'رقم الطلب',newRequest:'طلب خدمة أخرى',closing:'منتجك القادم يبدأ بمحادثة.',team:'دخول الفريق',lastStep:'خطوة أخيرة',reviewTitle:'راجع طلبك قبل الإرسال.',send:'إرسال طلب الخدمة',edit:'تعديل البيانات',unsure:'أحتاج مساعدتكم في اختيار الخدمة',select:'اختر الخدمة',namePlaceholder:'اسمك الكامل',briefPlaceholder:'ما الذي ترغب في بنائه أو تحسينه؟',nameError:'أدخل اسمًا من حرفين على الأقل.',phoneError:'أدخل جوالًا سعوديًا مثل 05XXXXXXXX أو رقمًا دوليًا يبدأ بـ +.',emailError:'أدخل بريدًا إلكترونيًا صحيحًا.',serviceError:'اختر خدمة أو اطلب مساعدتنا في الاختيار.',consentError:'موافقتك مطلوبة للتواصل بشأن الطلب.',disabled:'هذه معاينة فقط. لم يُرسل الطلب أو يُحفظ. سيُتاح الإرسال بعد اعتماد التفعيل.',sending:'جارٍ إرسال طلبك…',error:'تعذّر تأكيد إرسال الطلب. بقيت بياناتك كما هي؛ حاول الإرسال مجددًا وسنستخدم رقم الطلب نفسه لتجنّب التكرار.',rate:'تم إرسال عدة طلبات خلال وقت قصير. يرجى المحاولة بعد بضع دقائق.',validation:'يرجى تعديل البيانات ومراجعتها قبل الإرسال.',conflict:'تعذّر إرسال الطلب بهذا الرقم. عدّل البيانات ثم راجع الطلب مجددًا، أو تواصل معنا إذا استمرت المشكلة.',empty:'لم تُضف نبذة.',close:'إغلاق',nav:'التنقل'},
 en:{skip:'Skip to content',services:'Our services',contact:'Contact us',headline:'Your next idea.',highlight:'Built with you.',intro:'From a website that introduces your business to an app or system that runs it. We design and develop digital solutions around your needs and ambitions.',start:'Start your project',explore:'Explore services',sceneName:'Interactive ROWAIHY MIND core',sceneHelp:'Drag horizontally or use the left and right arrow keys to explore the core.',outputs:'Deliverables',offer:'WHAT WE BUILD',servicesTitle:'Services for your next move.',servicesIntro:'Choose the service closest to your needs. Still shaping your idea? We can help you find a starting point.',choose:'Request this service',formTitle:'Let’s talk about your project.',formIntro:'Tell us how to reach you and which service you need. We will review your request and discuss the details and next steps with you.',note:'You do not need a complete specification. A short idea is enough to start the conversation.',checking:'Checking request availability…',preview:'Review version — requests are not enabled yet. Try the form with synthetic details only.',offline:'Request availability could not be verified. You can review the form, but sending is currently unavailable.',serviceLabel:'Service required *',nameLabel:'Name *',phoneLabel:'Mobile number *',emailLabel:'Email address *',briefLabel:'Tell us about your project (optional)',consent:'I agree to the use of my details to contact me about this request.',privacy:'Your details and request are emailed to the PROJECT R STUDIO team for follow-up, and a confirmation is sent to your email address. Please do not include sensitive information.',review:'Review your request',required:'* Required fields · Submitting an inquiry does not require payment.',successTitle:'Thank you. Your request has been sent.',successText:'Your request and contact details have been sent to our team. We will review your request and get in touch soon.',confirmationText:'We have emailed you a confirmation.',receipt:'Request reference',newRequest:'Request another service',closing:'Your next product starts with a conversation.',team:'Team sign in',lastStep:'ONE LAST STEP',reviewTitle:'Review before sending.',send:'Send service request',edit:'Edit details',unsure:'Help me choose a service',select:'Choose a service',namePlaceholder:'Your full name',briefPlaceholder:'What would you like to build or improve?',nameError:'Enter a name with at least two characters.',phoneError:'Enter a Saudi mobile such as 05XXXXXXXX or an international number starting with +.',emailError:'Enter a valid email address.',serviceError:'Choose a service or ask for help choosing.',consentError:'Your consent is needed to contact you about this request.',disabled:'Preview only. Your request has not been sent or saved. Sending will be available once activation is approved.',sending:'Sending your request…',error:'We could not confirm your request. Your details are still here. Please retry; we will use the same reference to avoid duplicate notifications.',rate:'Several requests were sent in a short time. Please try again in a few minutes.',validation:'Please edit and review your details before sending.',conflict:'This reference could not be used. Edit your details and review the request again, or contact us if the problem continues.',empty:'No brief provided.',close:'Close',nav:'Navigation'}
};
const $=id=>document.getElementById(id),params=new URLSearchParams(location.search);
let lang=params.get('lang')==='en'?'en':'ar',enabled=false,availability='checking',busy=false,pending=null,confirmationSent=false;
const form=$('request-form'),dialog=$('review-dialog');
const t=key=>copy[lang][key];
function render(){
 document.documentElement.lang=lang;document.documentElement.dir=lang==='ar'?'rtl':'ltr';
 document.title='PROJECT R STUDIO | '+(lang==='ar'?'خدماتنا وطلب خدمة':'Services & contact');
 document.querySelectorAll('[data-copy]').forEach(el=>el.textContent=t(el.dataset.copy));
 $('language').textContent=lang==='ar'?'English':'العربية';$('language').lang=lang==='ar'?'en':'ar';
 $('navigation').setAttribute('aria-label',t('nav'));$('close-review').setAttribute('aria-label',t('close'));
 $('name').placeholder=t('namePlaceholder');$('brief').placeholder=t('briefPlaceholder');
 const selected=$('service').value||params.get('service')||'';
 $('service').replaceChildren(...[['',t('select')],...hubServices.map(s=>[s.id,s[lang]]),['unsure',t('unsure')]].map(([value,label])=>{const o=document.createElement('option');o.value=value;o.textContent=label;return o;}));$('service').value=selected;
 const expanded = new Set([...document.querySelectorAll('.service-card details[open]')].map(detail => detail.closest('article').dataset.service));
 $('service-grid').replaceChildren(...hubServices.map(service => {
  const article = document.createElement('article');
  article.className = 'service-card';
  article.dataset.service = service.id;
  const symbol = document.createElement('div');
  symbol.className = 'service-symbol';
  symbol.setAttribute('aria-hidden', 'true');
  for (let layer = 0; layer < 3; layer++) symbol.append(document.createElement('i'));
  const title = document.createElement('h3');
  title.textContent = service[lang];
  const description = document.createElement('p');
  description.textContent = service[lang + 'Text'];
  const detail = document.createElement('details');
  detail.open = expanded.has(service.id);
  const summary = document.createElement('summary');
  summary.textContent = t('outputs');
  const deliverables = document.createElement('p');
  deliverables.textContent = service[lang + 'Output'];
  detail.append(summary, deliverables);
  const button = document.createElement('button');
  button.type = 'button';
  button.textContent = t('choose');
  button.setAttribute('aria-label', t('choose') + ': ' + service[lang]);
  button.addEventListener('click', () => {
   if (form.hidden) $('new-request').click();
   $('service').value = service.id;
   location.hash = 'request';
   $('service').focus({preventScroll: true});
  });
  article.append(symbol, title, description, detail, button);
  return article;
 }));
 $('availability').hidden=enabled;$('availability').textContent=t(availability);
 renderSuccess();clearErrors();if(dialog.open)renderSummary();
}
function renderSuccess(){$('success-message').textContent=t('successText')+(confirmationSent?' '+t('confirmationText'):'');}
function clearErrors(){['name','phone','email','service','consent'].forEach(key=>{$(key+'-error').textContent='';$(key).removeAttribute('aria-invalid');});}
function validate(){
 clearErrors();const v=Object.fromEntries(new FormData(form));v.consent=$('consent').checked;
 let phone=v.phone.replace(/[٠-٩]/g,c=>String(c.charCodeAt(0)-1632)).replace(/[۰-۹]/g,c=>String(c.charCodeAt(0)-1776)).replace(/[\s()\-]/g,'');
 if(/^05\d{8}$/.test(phone))phone='+966'+phone.slice(1);if(phone.startsWith('00'))phone='+'+phone.slice(2);
 const errors=[];if(v.name.trim().length<2)errors.push('name');if(!/^\+[1-9]\d{7,14}$/.test(phone))errors.push('phone');if(!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v.email.trim()))errors.push('email');if(!v.service)errors.push('service');if(!v.consent)errors.push('consent');
 errors.forEach(key=>{$(key+'-error').textContent=t(key+'Error');$(key).setAttribute('aria-invalid','true');});
 if(errors.length){$(errors[0]).focus();return null;}return {service:v.service,name:v.name.trim(),email:v.email.trim().toLowerCase(),phone,brief:v.brief.trim(),website:v.website||'',consent:v.consent};
}
function renderSummary(){
 const v=pending.data;const service=hubServices.find(s=>s.id===v.service)?.[lang]||t('unsure');
 $('review-summary').replaceChildren(...[['serviceLabel',service],['nameLabel',v.name],['phoneLabel',v.phone],['emailLabel',v.email],['briefLabel',v.brief||t('empty')]].map(([key,value])=>{const row=document.createElement('div'),label=document.createElement('dt'),text=document.createElement('dd');label.textContent=t(key).replace(' *','');text.textContent=value;text.dir=['phoneLabel','emailLabel'].includes(key)?'ltr':'auto';row.append(label,text);return row;}));
 $('review-status').textContent=enabled?'':t('disabled');$('confirm-request').disabled=!enabled||busy;
}
form.addEventListener('submit',e=>{e.preventDefault();if(busy)return;const data=validate();if(!data)return;const key=JSON.stringify(data);if(!pending||pending.key!==key)pending={key,data,language:lang,requestId:crypto.randomUUID()};renderSummary();if(!dialog.open)dialog.showModal();});
function close(){if(!busy)dialog.close();}
dialog.addEventListener('cancel',e=>{if(busy)e.preventDefault();});$('close-review').onclick=close;$('edit-request').onclick=close;
$('confirm-request').addEventListener('click',async()=>{
 if(!enabled||busy||!pending)return;busy=true;$('confirm-request').disabled=true;$('edit-request').disabled=true;$('close-review').disabled=true;$('review-status').textContent=t('sending');
 try{
  const body=JSON.stringify({...pending.data,requestId:pending.requestId,language:pending.language});
  const response=await fetch('/api/service-request',{method:'POST',headers:{'Content-Type':'application/json','Accept':'application/json'},body,signal:AbortSignal.timeout(30000)});
  const result=await response.json();
  if(!response.ok||result?.ok!==true||typeof result.requestId!=='string'||!result.requestId.trim()){const message=response.status===429?'rate':response.status===400?'validation':response.status===409?'conflict':'error';$('review-status').textContent=t(message);return;}
  confirmationSent=result.confirmationSent===true;renderSuccess();dialog.close();$('receipt').textContent=result.requestId;form.hidden=true;$('success').hidden=false;$('success').focus();form.reset();pending=null;
 }catch{$('review-status').textContent=t('error');}
 finally{busy=false;$('confirm-request').disabled=!enabled;$('edit-request').disabled=false;$('close-review').disabled=false;}
});
$('new-request').onclick=()=>{if(busy)return;pending=null;confirmationSent=false;form.reset();clearErrors();$('receipt').textContent='';form.hidden=false;$('success').hidden=true;$('service').focus();};
$('language').onclick=()=>{lang=lang==='ar'?'en':'ar';const url=new URL(location.href);url.searchParams.set('lang',lang);history.replaceState(null,'',url);render();};
setupReactor($('reactor-scene'));
render();
try{const response=await fetch('/api/contact-config',{cache:'no-store',signal:AbortSignal.timeout(8000)});if(!response.ok)throw Error();const config=await response.json();enabled=config.enabled===true;availability=enabled?'':'preview';}catch{availability='offline';}
$('availability').hidden=enabled;$('availability').textContent=t(availability)||'';
