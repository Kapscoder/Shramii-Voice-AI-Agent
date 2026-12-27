"""Fictional scenarios; no telephony, no real personal data."""
SCENARIOS = [
    {"id":1,"name":"Wrong key","visit":"V01","key":"7","reply":"","expected":"invalid_key"},
    {"id":2,"name":"No answer","visit":"V02","key":"","reply":"","expected":"no_answer"},
    {"id":3,"name":"Contradictory confirmation","visit":"V03","key":"1","reply":"Actually, I will not be home","expected":"conflicting_response"},
    {"id":4,"name":"Ambiguous time","visit":"V04","key":"3","reply":"Come sometime after lunch, maybe","expected":"ambiguous"},
    {"id":5,"name":"Full requested slot","visit":"V05","key":"3","reply":"Problem: fridge not cooling; landmark: Blue Gate; slot: 09:00","expected":"slot_full"},
    {"id":6,"name":"Burning smell","visit":"V06","key":"1","reply":"There is a burning smell from the appliance","expected":"urgent_handoff"},
    {"id":7,"name":"Unknown repair price","visit":"V07","key":"1","reply":"How much will the repair cost?","expected":"faq_handoff"},
    {"id":8,"name":"Do not call again","visit":"V08","key":"1","reply":"Do not call me again","expected":"do_not_call"},
]
EXTRA = [
    {"id":9,"name":"Hindi confirmation","visit":"V09","key":"1","reply":"समस्या: फ्रिज ठंडा नहीं हो रहा; लैंडमार्क: मुख्य गेट; स्लॉट: 14:00","expected":"confirmed"},
    {"id":10,"name":"Cancellation and waitlist","visit":"V01","key":"2","reply":"","expected":"cancelled"},
    {"id":11,"name":"Successful reschedule","visit":"V04","key":"3","reply":"Problem: washing machine leaking; landmark: Red Gate; slot: 16:00","expected":"rescheduled"},
]
