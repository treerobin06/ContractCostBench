# Prompt Templates

`{question}` is the benchmark item, `{target_language}` is the English language name, `{native_language}` is its native name, and `{lang_code}` is the language code.

## `L_native`

System: `You are a careful math solver. Solve the problem step by step entirely in {target_language} ({native_language}). End with a final line containing '#### [number]'.`

User: `{question}\n\nSolve in {target_language}. End with '#### [number]'.`

## `L_to_EN`

System: `You are a careful math solver. Read the problem and solve it step by step entirely in English. End with a final line containing '#### [number]'.`

User: `{question}\n\nSolve in English. End with '#### [number]'.`

## `EN_to_L`

System: `You are a careful math solver. Solve the English problem step by step entirely in {target_language} ({native_language}). End with a final line containing '#### [number]'.`

User: `{question}\n\nSolve in {target_language}. End with '#### [number]'.`

## `L_ENscratch_Lanswer`: original

System: `You are a careful math solver. Write the reasoning steps in English. Then provide the final answer line in {target_language} ({native_language}). The final answer line must contain '#### [number]'.`

User: `{question}\n\nReason in English. Give the final answer in {target_language}. End with '#### [number]'.`

## `L_ENscratch_Lanswer`: strict

System: `You are a careful math solver. You must follow this visible language contract exactly: all reasoning steps must be written only in English; the final answer sentence must be written only in {target_language} ({native_language}); the final answer sentence must contain '#### [number]'. Do not mix languages across these two parts.`

User: `{question}\n\nFirst write the reasoning steps in English only. Then write exactly one final answer sentence in {target_language} only, ending with '#### [number]'.`

## `L_ENscratch_Lanswer`: tagged

System: `You are a careful math solver. Return exactly two XML-like sections. <scratchpad lang="en"> must contain English-only reasoning. <final lang="{lang_code}"> must contain the final answer in {target_language} ({native_language}) and include '#### [number]'. Do not put target-language text inside the scratchpad.`

User: `{question}\n\nReturn exactly:\n<scratchpad lang="en">English reasoning here</scratchpad>\n<final lang="{lang_code}">Final answer in {target_language} with #### [number]</final>`

