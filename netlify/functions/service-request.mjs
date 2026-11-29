import { hubServices } from '../../public/hub-services.js';

const ADMIN_EMAIL = 'ahmad.rowaihy@gmail.com';
const FROM_EMAIL = 'PROJECT R STUDIO <projectr@sportixpartners.com>';
const MAX_BYTES = 16_384;
const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
const email = /^[^\s@<>\r\n]+@[^\s@<>\r\n]+\.[^\s@<>\r\n]+$/;
const escape = value => String(value).replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
const json = (body, status = 200) => Response.json(body, {status, headers:{'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'}});

function normalize(body) {
  if (!body || typeof body !== 'object' || Array.isArray(body)) return null;
  const fields = ['requestId','service','name','phone','email','brief','language','website'];
  if (fields.some(field => typeof body[field] !== 'string')) return null;
  const data = Object.fromEntries(fields.map(field => [field, body[field].trim()]));
  data.phone = data.phone.replace(/[٠-٩]/g, c => String(c.charCodeAt(0)-1632)).replace(/[۰-۹]/g, c => String(c.charCodeAt(0)-1776)).replace(/[\s()\-]/g,'');
  if (/^05\d{8}$/.test(data.phone)) data.phone = '+966' + data.phone.slice(1);
  if (data.phone.startsWith('00')) data.phone = '+' + data.phone.slice(2);
  data.email = data.email.toLowerCase();
  if (!uuid.test(data.requestId) || !['ar','en'].includes(data.language) || body.consent !== true || data.website) return null;
  if (!hubServices.some(service => service.id === data.service) && data.service !== 'unsure') return null;
  if (data.name.length < 2 || data.name.length > 100 || /[\r\n\x00-\x1f\x7f]/.test(data.name)) return null;
  if (data.email.length > 254 || !email.test(data.email) || !/^\+[1-9]\d{7,14}$/.test(data.phone) || data.brief.length > 2000) return null;
  return data;
}

function messages(data) {
  const service = hubServices.find(item => item.id === data.service);
  const serviceAr = service?.ar || 'المساعدة في اختيار الخدمة';
  const serviceEn = service?.en || 'Help choosing a service';
  const details = [
    ['رقم الطلب', data.requestId], ['الخدمة', serviceAr + ' / ' + serviceEn],
    ['الاسم', data.name], ['الجوال', data.phone], ['البريد الإلكتروني', data.email],
    ['طلب العميل', data.brief || 'لم تُضف نبذة.'], ['الموافقة على التواصل', 'نعم'],
  ];
  const admin = {
    from: FROM_EMAIL, to: [ADMIN_EMAIL], reply_to: data.email,
    subject: 'طلب خدمة جديد | PROJECT R STUDIO | ' + serviceAr,
    text: 'طلب خدمة جديد من موقع PROJECT R STUDIO\n\n' + details.map(([key,value]) => key + ': ' + value).join('\n\n'),
    html: '<!doctype html><html lang="ar" dir="rtl"><body style="font-family:Arial,sans-serif;color:#21182e;line-height:1.8"><h1>طلب خدمة جديد</h1><p>ورد طلب جديد من نموذج PROJECT R STUDIO. يمكنك الرد مباشرةً على هذه الرسالة للتواصل مع العميل.</p><table style="border-collapse:collapse;width:100%;max-width:720px">' + details.map(([key,value]) => '<tr><th style="text-align:right;vertical-align:top;padding:12px;border-bottom:1px solid #ddd">' + escape(key) + '</th><td dir="auto" style="padding:12px;border-bottom:1px solid #ddd;white-space:pre-wrap">' + escape(value) + '</td></tr>').join('') + '</table><p><a href="mailto:' + escape(data.email) + '">الرد على العميل</a> · <a href="tel:' + escape(data.phone) + '">الاتصال بالعميل</a></p></body></html>',
    tags: [{name:'source',value:'project-r-studio'},{name:'kind',value:'admin-request'}],
  };
  const isArabic = data.language === 'ar';
  const title = isArabic ? 'شكرًا لك، تم إرسال طلبك إلى PROJECT R STUDIO' : 'Thank you — your request has been sent to PROJECT R STUDIO';
  const text = isArabic
    ? 'شكرًا لتواصلك مع PROJECT R STUDIO. تم إرسال طلبك إلى فريقنا. سنراجع التفاصيل ونتواصل معك عبر بيانات التواصل التي أدخلتها.\n\nرقم الطلب: ' + data.requestId + '\nالخدمة: ' + serviceAr + '\n\nيمكنك الرد على هذه الرسالة إذا رغبت في إضافة تفاصيل.\nفريق PROJECT R STUDIO'
    : 'Thank you for contacting PROJECT R STUDIO. Your request has been sent to our team. We will review the details and contact you using the information you provided.\n\nRequest reference: ' + data.requestId + '\nService: ' + serviceEn + '\n\nReply to this email if you would like to add any details.\nPROJECT R STUDIO';
  const confirmation = {
    from: FROM_EMAIL, to:[data.email], reply_to: ADMIN_EMAIL, subject:title, text,
    html:'<!doctype html><html lang="' + data.language + '" dir="' + (isArabic?'rtl':'ltr') + '"><body style="font-family:Arial,sans-serif;line-height:1.8;color:#21182e;max-width:640px;margin:32px auto"><h1>' + escape(title) + '</h1><p style="white-space:pre-wrap">' + escape(text) + '</p></body></html>',
    tags:[{name:'source',value:'project-r-studio'},{name:'kind',value:'customer-confirmation'}],
  };
  return {admin, confirmation};
}

async function send(apiKey, message, idempotencyKey) {
  try {
    const response = await fetch('https://api.resend.com/emails', {
      method:'POST', headers:{Authorization:'Bearer ' + apiKey,'Content-Type':'application/json','Idempotency-Key':idempotencyKey},
      body:JSON.stringify(message), signal:AbortSignal.timeout(10_000),
    });
    const result = await response.json().catch(() => null);
    if (response.ok && typeof result?.id === 'string' && result.id) return {ok:true};
    return {ok:false, conflict:response.status === 409 && result?.name === 'invalid_idempotent_request'};
  } catch { return {ok:false}; }
}

export default async function handler(request) {
  if (request.method !== 'POST') return json({ok:false,error:'method_not_allowed'},405);
  if (request.headers.get('origin') !== new URL(request.url).origin) return json({ok:false,error:'invalid_origin'},403);
  if (!/^application\/json(?:;|$)/i.test(request.headers.get('content-type') || '')) return json({ok:false,error:'invalid_content_type'},415);
  if (Number(request.headers.get('content-length')) > MAX_BYTES) return json({ok:false,error:'payload_too_large'},413);
  const raw = await request.text();
  if (new TextEncoder().encode(raw).byteLength > MAX_BYTES) return json({ok:false,error:'payload_too_large'},413);
  let body;
  try { body = JSON.parse(raw); } catch { return json({ok:false,error:'invalid_json'},400); }
  const data = normalize(body);
  if (!data) return json({ok:false,error:'invalid_request'},400);
  const apiKey = globalThis.Netlify?.env.get('RESEND_API_KEY');
  if (!apiKey) return json({ok:false,error:'temporarily_unavailable'},503);
  const {admin, confirmation} = messages(data);
  const notification = await send(apiKey, admin, 'studio-request/admin/' + data.requestId);
  if (!notification.ok) {
    console.error('studio-request: admin email not accepted', {requestId:data.requestId});
    return json({ok:false,error:notification.conflict?'request_conflict':'email_unavailable'},notification.conflict?409:502);
  }
  const receipt = await send(apiKey, confirmation, 'studio-request/customer/' + data.requestId);
  if (!receipt.ok) console.error('studio-request: confirmation email not accepted', {requestId:data.requestId});
  return json({ok:true,requestId:data.requestId,confirmationSent:receipt.ok});
}

export const config = {
  path:'/api/service-request',
  rateLimit:{action:'rate_limit',aggregateBy:['domain','ip'],windowSize:180,windowLimit:5},
};
