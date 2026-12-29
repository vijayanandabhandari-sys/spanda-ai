import { createContext, useContext, useEffect, useMemo, useState } from 'react'

// key: [English, Hindi]
const T = {
  tagline: ['One photo. One action. Better cities.', 'एक फोटो। एक कदम। बेहतर शहर।'],
  hero: ['See a problem? Let AI take action.', 'समस्या दिखी? AI\u00a0को काम पर\u00a0लगाइए।'],
  hero_sub: ['For Lucknow. In Hindi and English.', 'लखनऊ के लिए। हिंदी और अंग्रेज़ी में।'],
  report: ['Report a civic issue', 'समस्या बताएँ'],
  take_photo: ['Take a photo', 'फोटो खींचें'], upload: ['Upload an image', 'फोटो अपलोड करें'], describe: ['Describe an issue', 'बोलकर या लिखकर बताएँ'], mine: ['View my complaints', 'मेरी शिकायतें'],
  describe_hint: ['For water, electricity and anything a photo cannot show', 'पानी, बिजली और जो फोटो में न दिखे'],
  home: ['Home', 'होम'], complaints: ['Complaints', 'शिकायतें'], map: ['Map', 'नक्शा'], departments: ['Departments', 'विभाग'], account: ['Account', 'खाता'], back: ['Back', 'वापस'],
  try_demo: ['See a demonstration', 'डेमो देखें'], demo_banner: ['Demonstration. Nothing is sent to any government office.', 'यह डेमो है। किसी सरकारी दफ़्तर को कुछ नहीं भेजा जाता।'],
  what_happened: ['What is the problem?', 'क्या समस्या है?'],
  desc_ph: ['Example: no water in our lane since Monday morning', 'जैसे: सोमवार सुबह से हमारी गली में पानी नहीं आ रहा'],
  speak: ['Speak', 'बोलें'], stop: ['Stop', 'रोकें'], listening: ['Listening. Speak now.', 'सुन रहे हैं। बोलिए।'],
  voice_note: ["Your browser's speech service turns your voice into text. SPANDA does not record audio.", 'आपके ब्राउज़र की सेवा आवाज़ को लिखाई में बदलती है। SPANDA ऑडियो रिकॉर्ड नहीं करता।'],
  voice_none: ['Voice typing is not available in this browser. Use the microphone on your keyboard.', 'इस ब्राउज़र में आवाज़ से लिखना उपलब्ध नहीं है। कीबोर्ड का माइक इस्तेमाल करें।'],
  continue: ['Continue', 'आगे बढ़ें'], change: ['Change', 'बदलें'], save: ['Save', 'सहेजें'], cancel: ['Cancel', 'रद्द करें'], retry: ['Try again', 'फिर कोशिश करें'], close: ['Close', 'बंद करें'],
  your_report: ['Your report', 'आपकी रिपोर्ट'],
  s1: ['Analysing your report', 'आपकी रिपोर्ट समझी जा रही है'], s2: ['Identifying the location', 'जगह पहचानी जा रही है'], s3: ['Finding the responsible department', 'ज़िम्मेदार विभाग खोजा जा रहा है'], s4: ['Preparing your complaint', 'शिकायत तैयार की जा रही है'],
  d1: ['Issue', 'समस्या'], d2: ['Location', 'जगह'], d3: ['Responsible department', 'ज़िम्मेदार विभाग'], d4: ['Complaint ready', 'शिकायत तैयार है'],
  ai_clear: ['Recognised from your photo', 'आपकी फोटो से पहचाना'], ai_text: ['Understood from your words', 'आपके शब्दों से समझा'], you_chose: ['Chosen by you', 'आपने चुना'],
  ask_possible: ['Is this the problem?', 'क्या यही समस्या है?'], ask_unsure: ["We couldn't tell what the problem is. Please choose.", 'समस्या पहचान में नहीं आई। कृपया चुनें।'],
  ask_light: ['We can see a streetlight, but a photo cannot show whether it works at night. Is it out of order?', 'स्ट्रीटलाइट दिख रही है, पर फोटो से पता नहीं चलता कि रात में जलती है या नहीं। क्या यह खराब है?'],
  ask_conflict: ['Your words and photo point to different problems. Which one is it?', 'आपके शब्द और फोटो अलग-अलग समस्या बताते हैं। कौन-सी सही है?'],
  no_model: ['Photo recognition is not installed on this server. Please choose the problem.', 'इस सर्वर पर फोटो पहचान उपलब्ध नहीं है। कृपया समस्या चुनें।'],
  yes_is: ['Yes, {x}', 'हाँ, {x}'], something_else: ['Something else', 'कुछ और'],
  where: ['Where is the problem?', 'समस्या कहाँ है?'], use_here: ['Use my current location', 'मेरी अभी की जगह लें'], use_photo_loc: ['Use the location saved in the photo', 'फोटो में दर्ज जगह लें'], pick_map: ['Choose on the map', 'नक्शे पर चुनें'],
  loc_why: ['Your exact location is only used in the complaint. It is never shown publicly.', 'सटीक जगह सिर्फ़ शिकायत में जाती है। यह सार्वजनिक नहीं होती।'],
  loc_wait: ['Waiting for your location. Allow access if your phone asks.', 'जगह का इंतज़ार है। फ़ोन पूछे तो अनुमति दें।'],
  loc_denied: ['Location is off. Choose the place on the map.', 'लोकेशन बंद है। नक्शे पर जगह चुनें।'], loc_rough: ['Your phone gave only a rough location (within {m} m). Move the pin to the exact spot.', 'फ़ोन ने केवल मोटी जगह बताई ({m} मी. के भीतर)। पिन को सही जगह ले जाएँ।'],
  map_help: ['Tap the map or drag the pin to the exact spot.', 'नक्शे पर टैप करें या पिन को सही जगह खींचें।'], use_pin: ['Use this spot', 'यह जगह लें'], near: ['Near {x}', '{x} के पास'],
  no_ward: ['Ward not known: no open ward map exists for Lucknow.', 'वार्ड पता नहीं: लखनऊ का खुला वार्ड नक्शा उपलब्ध नहीं है।'], add_ward: ['Add ward (optional)', 'वार्ड जोड़ें (वैकल्पिक)'],
  uncertain: ["We aren't sure who is responsible here.", 'हमें पक्का नहीं पता कि यहाँ कौन ज़िम्मेदार है।'], outside_limits: ['This spot may be outside city limits, so Nagar Nigam may not cover it.', 'यह जगह शहर की सीमा से बाहर हो सकती है, इसलिए नगर निगम के दायरे में न हो।'],
  in_cantt: ['This spot appears to be in Lucknow Cantonment.', 'यह जगह लखनऊ छावनी में लगती है।'], demo_ref: ['Demo number', 'डेमो संख्या'],
  choose_dept: ['Choose where to send it:', 'चुनें कि कहाँ भेजना है:'], send_other: ['Send to a different department', 'दूसरे विभाग को भेजें'],
  details_help: ['Tick what applies. It raises the severity.', 'जो सही हो उसे चुनें। इससे गंभीरता बढ़ती है।'],
  danger: ['Someone could get hurt', 'किसी को चोट लग सकती है'], sensitive_place: ['Near a school or hospital', 'स्कूल या अस्पताल के पास'], blocking: ['Blocks the way', 'रास्ता रुक रहा है'], long_running: ['Going on for days', 'कई दिनों से है'],
  add_words: ['Add details in your own words', 'अपने शब्दों में और बताएँ'], severity: ['Severity', 'गंभीरता'], low: ['Low', 'कम'], medium: ['Medium', 'मध्यम'], high: ['High', 'अधिक'], because: ['because:', 'क्योंकि:'],
  base_1: ['this kind of issue starts low', 'ऐसी समस्या कम से शुरू होती है'], base_2: ['this kind of issue starts at low to medium', 'ऐसी समस्या कम-मध्यम से शुरू होती है'], base_3: ['it affects an essential service', 'यह ज़रूरी सेवा से जुड़ी है'],
  check: ['Check your complaint', 'अपनी शिकायत जाँच लें'], check_sub: ['Nothing has been sent yet.', 'अभी कुछ भेजा नहीं गया है।'], edit_text: ['Edit text', 'लिखाई बदलें'], prepare_again: ['Prepare complaint', 'शिकायत तैयार करें'],
  dup_title: ['Someone may have reported this already', 'शायद यह पहले ही बताई जा चुकी है'], dup_item: ['{m} m away, reported {d}', '{m} मी. दूर, {d} को बताई गई'], dup_similar: ['photo looks similar', 'फोटो मिलती-जुलती है'], dup_mine: ['your own report', 'आपकी अपनी रिपोर्ट'], me_too: ['Add my support', 'मेरा समर्थन जोड़ें'], supported: ['Support added. You can stop here, or still send your own complaint.', 'समर्थन जुड़ गया। आप यहीं रुक सकते हैं या अपनी शिकायत भी भेज सकते हैं।'],
  how_send: ['How do you want to send it?', 'कैसे भेजना चाहते हैं?'], needs_otp: ['needs OTP', 'OTP चाहिए'], second_src: ['Number not confirmed on an official site', 'नंबर की पुष्टि सरकारी साइट पर नहीं हुई'],
  draft_help: ['Your email app opens with the complaint filled in. Attach the photo before sending.', 'ईमेल ऐप में शिकायत भरी हुई खुलेगी। भेजने से पहले फोटो जोड़ें।'],
  reply_email: ['Your email, so the office can reply', 'आपका ईमेल, ताकि दफ़्तर जवाब दे सके'], reply_help: ['SPANDA sends the complaint and photo for you, and the office will see this address. Leave it empty to open a draft in your own email app.', 'SPANDA आपकी ओर से शिकायत और फोटो भेजेगा और दफ़्तर को यह पता दिखेगा। अपने ईमेल ऐप में ड्राफ़्ट खोलने के लिए इसे खाली छोड़ें।'],
  send_email: ['Confirm and send email', 'पुष्टि करें और ईमेल भेजें'], open_draft: ['Confirm and create email draft', 'पुष्टि करें और ईमेल ड्राफ़्ट बनाएँ'],
  st_mailed: ['Email sent', 'ईमेल भेज दिया गया'], st_mailed_x: ['Sent to {x}. The complaint is not registered until the office replies with a number.', '{x} को भेजा गया। दफ़्तर से संख्या मिलने तक शिकायत दर्ज नहीं मानी जाएगी।'], e_mail_failed: ['The email could not be sent. Open the draft below and send it yourself.', 'ईमेल नहीं भेजा जा सका। नीचे ड्राफ़्ट खोलकर खुद भेजें।'], e_already_emailed: ['This office has already been emailed about this report.', 'इस रिपोर्ट के लिए इस दफ़्तर को ईमेल पहले ही भेजा जा चुका है।'], when_reply: ['When they reply, enter the complaint number', 'जवाब आने पर शिकायत संख्या यहाँ लिखें'],
  consent: ['I have checked this complaint. It is true to the best of my knowledge, and I want to send it.', 'मैंने शिकायत जाँच ली है। मेरी जानकारी में यह सही है और मैं इसे भेजना चाहता/चाहती हूँ।'],
  share_pub: ['Count this on the public map, without the exact spot, photo or my details', 'इसे सार्वजनिक नक्शे में गिनें, सटीक जगह, फोटो या मेरी जानकारी के बिना'],
  confirm: ['Confirm and continue', 'पुष्टि करें और आगे बढ़ें'], confirm_demo: ['Confirm (simulated)', 'पुष्टि करें (डेमो)'],
  st_ready: ['Ready to submit', 'भेजने के लिए तैयार'], st_ready_x: ['The complaint is prepared. Nothing has been sent.', 'शिकायत तैयार है। अभी कुछ भेजा नहीं गया।'],
  st_manual: ['Your action is needed', 'आपको एक कदम पूरा करना है'], st_manual_x: ['This office has no open system SPANDA can file into, so the last step is yours.', 'इस दफ़्तर का कोई खुला सिस्टम नहीं है जिसमें SPANDA शिकायत दर्ज कर सके, इसलिए आख़िरी कदम आपका है।'],
  st_ok: ['Complaint registered', 'शिकायत दर्ज हो गई'], st_ok_citizen: ['Based on the reference number you entered. SPANDA has not checked it with the office.', 'आपकी दर्ज संदर्भ संख्या के आधार पर। SPANDA ने दफ़्तर से इसकी जाँच नहीं की है।'], st_ok_api: ["Confirmed by the authority's system.", 'विभाग के सिस्टम से पुष्टि हुई।'],
  st_sim: ['Simulated registration', 'नकली पंजीकरण (डेमो)'], st_sim_x: ['This is a demonstration. No government office received anything, and the number below is not real.', 'यह डेमो है। किसी सरकारी दफ़्तर को कुछ नहीं मिला और नीचे की संख्या असली नहीं है।'],
  st_failed: ['Submission failed', 'भेजना असफल रहा'],
  open_whatsapp: ['Open WhatsApp', 'व्हाट्सऐप खोलें'], open_email: ['Open email', 'ईमेल खोलें'], open_phone: ['Call {x}', '{x} पर कॉल करें'], open_web_portal: ['Open the official site', 'सरकारी साइट खोलें'],
  copy: ['Copy complaint', 'शिकायत कॉपी करें'], copied: ['Copied', 'कॉपी हो गई'], share_photo: ['Share photo and complaint', 'फोटो और शिकायत साझा करें'], save_photo: ['Save photo', 'फोटो सहेजें'],
  then_ref: ['After sending, enter the complaint number they give you', 'भेजने के बाद मिली शिकायत संख्या यहाँ लिखें'], ref_no: ['Official complaint number', 'सरकारी शिकायत संख्या'], save_ref: ['Save number', 'संख्या सहेजें'], sent_noref: ['I sent it but got no number', 'भेज दी, पर संख्या नहीं मिली'], sent_noref_done: ['Marked as sent by you. Add the number when you get it.', 'आपके अनुसार भेजी जा चुकी है। संख्या मिलने पर जोड़ें।'],
  other_way: ['Send another way', 'दूसरे तरीके से भेजें'], escalate: ['No response? Escalate through the state portal', 'जवाब नहीं मिला? राज्य पोर्टल पर आगे बढ़ाएँ'],
  progress: ['Progress', 'प्रगति'], update_q: ['Has anything changed?', 'क्या कुछ बदला है?'], update_help: ['SPANDA cannot see government systems. Record what the office tells you or what you see.', 'SPANDA सरकारी सिस्टम नहीं देख सकता। दफ़्तर ने जो बताया या जो दिखे, वह दर्ज करें।'],
  note_ph: ['Note (optional)', 'टिप्पणी (वैकल्पिक)'], by_citizen: ['by you', 'आपके द्वारा'], by_staff: ['by dashboard staff', 'डैशबोर्ड कर्मचारी द्वारा'], by_system: ['by SPANDA', 'SPANDA द्वारा'], by_simulator: ['simulated', 'डेमो'],
  draft: ['Draft', 'ड्राफ़्ट'], awaiting_confirmation: ['Awaiting confirmation', 'पुष्टि बाकी'], submitted: ['Submitted', 'भेजी गई'], acknowledged: ['Acknowledged', 'स्वीकार की गई'], in_progress: ['In progress', 'काम जारी'], resolved: ['Resolved', 'हल हुई'], rejected: ['Rejected', 'अस्वीकृत'], needs_attention: ['Needs attention', 'ध्यान चाहिए'],
  delete_report: ['Delete this report', 'यह रिपोर्ट मिटाएँ'], delete_sure: ['Delete this report and its photo from SPANDA? This does not withdraw a complaint you already sent.', 'यह रिपोर्ट और फोटो SPANDA से मिटाएँ? पहले भेजी गई शिकायत इससे वापस नहीं होगी।'],
  none_yet: ['No complaints yet', 'अभी कोई शिकायत नहीं'], none_yet_x: ['Report your first issue and it will appear here.', 'पहली समस्या बताएँ, वह यहाँ दिखेगी।'], spanda_id: ['SPANDA ID', 'SPANDA ID'], reported: ['Reported', 'बताई गई'], updated: ['Last updated', 'पिछला बदलाव'], sent_via: ['Sent through', 'माध्यम'],
  map_title: ['Reports around Lucknow', 'लखनऊ की रिपोर्टें'], map_x: ['Counts within 500 m squares, only from people who agreed to share. Exact places are never shown.', '500 मी. के खानों में गिनती, केवल उनकी जिन्होंने अनुमति दी। सटीक जगह कभी नहीं दिखाई जाती।'], all_issues: ['All issues', 'सभी समस्याएँ'], map_empty: ['No shared reports here yet.', 'यहाँ अभी कोई साझा रिपोर्ट नहीं है।'], show_sim: ['Show simulated data', 'डेमो डेटा दिखाएँ'], sim_data: ['Simulated data, not real reports', 'डेमो डेटा, असली रिपोर्ट नहीं'], n_reports: ['{n} reports', '{n} रिपोर्ट'],
  dep_title: ['Who handles what', 'कौन क्या देखता है'], dep_x: ['Every contact below shows where it was checked and when. Always follow the office if it tells you otherwise.', 'हर संपर्क के साथ लिखा है कि वह कहाँ और कब जाँचा गया। दफ़्तर कुछ और बताए तो वही मानें।'], official: ['Official source', 'सरकारी स्रोत'], unofficial: ['Unofficial source', 'गैर-सरकारी स्रोत'], checked: ['checked {d}', '{d} को जाँचा'], source: ['Source', 'स्रोत'],
  acc_guest: ['You can report without an account. Create one to see your complaints on other devices.', 'बिना खाते के भी शिकायत कर सकते हैं। दूसरे फ़ोन पर शिकायतें देखने के लिए खाता बनाएँ।'], email: ['Email', 'ईमेल'], password: ['Password (at least 10 characters)', 'पासवर्ड (कम से कम 10 अक्षर)'], name_opt: ['Name (optional)', 'नाम (वैकल्पिक)'], sign_in: ['Sign in', 'साइन इन करें'], create_acc: ['Create account', 'खाता बनाएँ'], have_acc: ['I already have an account', 'मेरा खाता है'], need_acc: ['Create a new account', 'नया खाता बनाएँ'], sign_out: ['Sign out', 'साइन आउट करें'], signed_as: ['Signed in as {x}', '{x} के रूप में साइन इन'],
  dashboard: ['Open dashboard', 'डैशबोर्ड खोलें'], privacy: ['Your privacy', 'आपकी निजता'], privacy_1: ['Photos are stripped of hidden data and only you can open them. Dashboard staff can view one, and each view is logged.', 'फोटो से छिपी जानकारी हटा दी जाती है और उसे केवल आप खोल सकते हैं। डैशबोर्ड कर्मचारी देख सकते हैं और हर बार का रिकॉर्ड रहता है।'], privacy_2: ['Map pictures and street names come from OpenStreetMap, which receives the area you look at.', 'नक्शा और सड़कों के नाम OpenStreetMap से आते हैं, जिसे देखे गए इलाके की जानकारी मिलती है।'], erase: ['Delete all my data', 'मेरा सारा डेटा मिटाएँ'], erase_sure: ['Delete your account, reports and photos from SPANDA? This cannot be undone.', 'SPANDA से आपका खाता, रिपोर्ट और फोटो मिटाएँ? इसे वापस नहीं लाया जा सकता।'],
  demo_title: ['Demonstrations', 'डेमो'], demo_x: ['Each one runs the real recognition, location, routing and complaint steps. Only the final submission is simulated.', 'पहचान, जगह, विभाग और शिकायत के चरण असली हैं। केवल आख़िरी पंजीकरण नकली है।'], demo_start: ['Start', 'शुरू करें'], photo_credit: ['Photos: {x}', 'फोटो: {x}'],
  loading: ['Loading', 'लोड हो रहा है'],
  e_generic: ['Something went wrong. Try again.', 'कुछ गड़बड़ हुई। फिर कोशिश करें।'], e_offline: ['No connection. Check your internet and try again.', 'इंटरनेट नहीं है। जाँचकर फिर कोशिश करें।'], e_bad_image: ['This file is not a photo we can read. Use a JPEG, PNG or WebP.', 'यह फोटो पढ़ी नहीं जा सकी। JPEG, PNG या WebP चुनें।'], e_file_too_large: ['This photo is too large. Choose one under 12 MB.', 'फोटो बहुत बड़ी है। 12 MB से छोटी चुनें।'], e_outside_pilot_area: ['SPANDA works only in Lucknow district for now. Move the pin if this is wrong.', 'SPANDA अभी केवल लखनऊ ज़िले में है। जगह गलत हो तो पिन हटाएँ।'], e_too_many_requests: ['Too many attempts. Wait a while and try again.', 'बहुत ज़्यादा कोशिशें हुईं। थोड़ी देर बाद करें।'], e_wrong_credentials: ['Email or password is wrong.', 'ईमेल या पासवर्ड गलत है।'], e_email_in_use: ['This email already has an account. Sign in instead.', 'इस ईमेल का खाता पहले से है। साइन इन करें।'], e_not_found: ["This report isn't available on this device.", 'यह रिपोर्ट इस फ़ोन पर उपलब्ध नहीं है।'], e_staff_only: ['Sign in with a dashboard account.', 'डैशबोर्ड खाते से साइन इन करें।'], e_note_needed: ['Write what this update is based on.', 'लिखें कि यह बदलाव किस आधार पर है।'],
}

const Ctx = createContext()
export function LangProvider({ children }) {
  const [lang, setLang] = useState(() => {
    try { return localStorage.getItem('lang') || (navigator.language.startsWith('hi') ? 'hi' : 'en') } catch { return 'en' }
  })
  useEffect(() => { document.documentElement.lang = lang; try { localStorage.setItem('lang', lang) } catch { /* private mode */ } }, [lang])
  const v = useMemo(() => {
    const t = (k, vars = {}) => Object.entries(vars).reduce((s, [a, b]) => s.replace(`{${a}}`, b), T[k]?.[lang === 'hi' ? 1 : 0] ?? k)
    return {
      lang, setLang, t,
      pick: (o, key = 'name') => (o ? o[`${key}_${lang}`] || o[`${key}_en`] : ''),
      err: (e) => t(T[`e_${e?.code}`] ? `e_${e.code}` : 'e_generic'),
      date: (d, time) => new Date(d).toLocaleString(lang === 'hi' ? 'hi-IN' : 'en-IN', { day: 'numeric', month: 'short', year: 'numeric', ...(time && { hour: 'numeric', minute: '2-digit' }) }),
    }
  }, [lang])
  return <Ctx.Provider value={v}>{children}</Ctx.Provider>
}
export const useLang = () => useContext(Ctx)
