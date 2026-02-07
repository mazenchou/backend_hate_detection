from app.services.rewrite_service import rewrite_hate_speech

result = rewrite_hate_speech("Yekhreb daro el-wafed!")
print("Language detected:", "ar_TN")
print("Explanation:", result["explanation"])
print("Empathy:", result["empathy_narrative"])
print("Rewrite:", result["rewrite"])