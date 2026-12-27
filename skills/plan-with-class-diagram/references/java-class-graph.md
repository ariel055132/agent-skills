# Java 類別結構的呼叫與資料契約

用途是取得從指定入口出發、數量與輸出大小受限的原始碼結構。AI 先讀摘要，再按檔案與行號閱讀需要的實作。結果是局部架構；沒有出現在摘要中的型別，不能據此判定專案不存在該型別。

## 呼叫

先依 [python-runtime.md](python-runtime.md) 準備隔離環境，再呼叫本套件的 `scripts/extract_java_class_graph.py`：

```text
uv run --locked --script "<Skill目錄>/scripts/extract_java_class_graph.py" --project "<專案目錄>" --entry com.example.OrderService --max-classes 30
```

| 參數 | 契約 |
|---|---|
| `--project` | 必填；既有專案目錄，相對路徑以呼叫者工作目錄為準 |
| `--entry` | 必填；原始碼中的完整型別名稱，如 `com.example.Outer.Inner`；default package 可用 `Root` |
| `--source-root` | 可重複；目錄須位於專案內，相對路徑以 `--project` 為準，用來處理特殊配置或縮小模組範圍 |
| `--max-classes` | 正整數，預設 30；包含入口與所有納入的 class/interface/enum/record/具名巢狀型別 |
| `--max-files` | 正整數，未指定時跟隨 `--max-classes`；限制實際送入 Parser 的檔案數，包含語法錯誤與用於定位的候選檔 |
| `--max-file-bytes` | 正整數，預設 1,048,576；單檔讀取與解析預算，過大檔案不送入 Parser |
| `--max-members` | 正整數，預設 20；每個類別的成員摘要上限，不影響該類別其餘宣告型別關係的提取 |
| `--max-output-bytes` | 正整數，預設 65,536；包含結尾換行的 UTF-8 JSON bytes 上限 |

預設先辨識專案內的 `src/main/java`，包含多模組配置；若沒有這種目錄，從專案目錄建立檔案路徑索引。來源探索會略過常見產物、測試、版本管理及環境目錄，不跟隨目錄或檔案 symlink。已辨識或明確指定的 source root 內，`build`、`test`、`out` 可是合法 package，因此保留。未讀取 Maven／Gradle 設定或依賴 classpath；特殊 source sets 請明確傳入 `--source-root`。

路徑探索只列舉檔名。Parser 按需處理與入口或型別參照相符的候選檔，不先建立全專案語法樹索引。同次執行每個檔案最多解析一次。因為一個 Java 檔案可以宣告多個型別，類別預算不等同 Parser 看到的宣告數；`--max-files` 與 `--max-file-bytes` 另外限制解析工作量。

## 提取內容與探索順序

支援 class、interface、enum、record、annotation type 與具名成員型別。讀取宣告的修飾詞、欄位、建構子、方法、record components、enum constants 及來源位置。方法本文與欄位初始值不輸出；方法內的 local class 與匿名類別不作為圖節點。

- 入口算第一個節點，以廣度優先順序展開。
- 同一節點先處理繼承／實作，再處理欄位，最後處理參數、回傳與泛型依賴；同優先順序依參照名稱排序。
- 具名型別去重，循環依賴不重複展開。達到類別預算後繼續整理已納入節點之間可確認的關係，停止為新節點解析檔案。
- 明確名稱、package、import、同檔案宣告、巢狀成員及可在來源範圍確認的繼承成員用於定位。已確認的繼承巢狀型別優先於同 package／import 同名型別；祖先不可取得或可見性不能確定時，回報 `unresolved_inheritance`，不假定沒有遮蔽。
- 型別參數如 `T`、`Q` 不當作專案類別；泛型引數、陣列元素與泛型 bounds 會提取其具體型別參照。
- record compact constructor 使用 record components 呈現建構子簽名與參數關係。explicit receiver 另放在成員的 `receiver` 欄，不當作呼叫參數。

| 關係 `kind` | 意義 |
|---|---|
| `extends` | 繼承的外層型別（含 interface extends） |
| `implements` | 實作的外層介面 |
| `field_type` | 欄位或 record component 宣告中的型別依賴 |
| `parameter_type` | 建構子／方法參數宣告中的型別依賴 |
| `return_type` | 方法回傳宣告中的型別依賴 |
| `type_argument` | 繼承／實作的泛型引數或宣告的泛型 bounds 依賴 |

例如 `class A extends Base<Model>` 會產生 `A → Base: extends` 與 `A → Model: type_argument`，不會把 Model 誤標為 A 的父類別。`List<Model>` 欄位對 List 與 Model 都屬於欄位型別依賴。

## JSON v1

stdout 是單一 JSON object。以下是欄位結構，實際內容由輸入決定：

```json
{
  "schema_version": 1,
  "entry": "example.Root",
  "classes": [],
  "relations": [],
  "scope": {
    "source_roots": ["src/main/java"],
    "direction": "outgoing",
    "limits": {},
    "partial": false,
    "truncated": false,
    "truncation_reasons": [],
    "summary_truncated": false,
    "summary_omissions": {"members": 0, "diagnostic_samples": 0, "relations": 0, "classes": 0}
  },
  "diagnostics": {"counts": {}, "samples": []},
  "stats": {}
}
```

此片段只展示欄位，不是成功案例：成功結果的 `classes` 一定包含入口。

- `classes`：依探索順序排列；每筆有 `id`（完整名稱）、`kind`、`modifiers`、`file`、`line`、`type_parameters`、`members`、`members_omitted`。每個成員有 `kind`、`name`、`signature`、`line`，有 explicit receiver 時另有 `receiver`。
- `relations`：依 source／target／kind 排序、去重；每筆有 `source`、`target`、`kind`、`evidence`、`occurrences`。`evidence` 保留第一個宣告位置的 `file`、`line`、`member`、`type_expression`。`occurrences` 是已發現參照按型別名稱、關係種類、成員名稱、行號及型別表達式去重後，再合併到相同方向／種類邊的數量；例如同一行、同一方法的兩個相同型別參數可能合併。它不是實際使用次數或 UML 多重性。兩端一定存在於輸出的 `classes`。
- 檔案位置相對於 `--project`，使用 `/` 分隔，行號從 1 開始。
- `scope.limits` 回報全部有效預算。`partial` 表示關係或型別範圍存在缺漏／未確認項；`truncated` 表示某項預算導致裁減；`summary_truncated` 表示成員／診斷摘要或輸出被省略。只因 `max_members` 省略成員時，關係提取仍可完整，不能把這件事等同探索失敗。
- `truncation_reasons` 使用 `max_classes`、`max_files`、`max_file_bytes`、`max_output_bytes`。依輸出 bytes 預算先省略診斷樣本、成員摘要，再省略關係與入口以外的類別；保留合法 JSON，無法容納最小入口 metadata 時結束碼為 2。
- `summary_omissions` 記錄本次已知的省略數量；成員總數以曾選入的類別為基準。不是全專案剩餘數量，也不是尚未解析檔案的類別總數。
- `diagnostics.counts` 依原因計數；`samples` 最多 20 筆，另受輸出 bytes 上限限制。樣本包含 `code`、`message`、`source`、`reference`、`relation`、`member`、`line`，有來源候選檔時另有 `file`。
- `stats` 有 `source_files_discovered`、`parsed_files`、`source_bytes_read`、`classes_selected`、`classes_emitted`、`relations_discovered`、`relations_emitted`。`source_bytes_read` 包含讀取後發現超限或非 UTF-8 的資料；Parser 呼叫數仍不超過檔案預算。

## 缺漏與靜態解析邊界

腳本是來源結構探索，不執行 Java 編譯器，也不讀取 JAR／module classpath。成功定位是來源範圍內的判斷，不保證整個專案在指定 JDK 上編譯成功。

- `not_in_source_scope` 表示未定位到來源宣告，可能是 JDK、外部套件、繼承成員或特殊來源配置；不宣稱已證明它是外部類別或不存在。
- `ambiguous_type` 表示多個來源宣告／import／繼承成員有歧義。多個 wildcard 中僅一個有來源、其他 namespace 無法驗證時，使用 `unverified_wildcard`。單一 wildcard 與隱含 `java.lang` 的定位仍屬來源範圍 best effort，無法排除完整 classpath 上的外部同名型別；對設計重要的綁定需定點核對。
- `unresolved_inheritance` 表示祖先或可見性不足以確認成員型別遮蔽。此時不能把其他同名候選直接當成確定依賴。
- `syntax_error`、`source_read_error` 表示候選檔無法提供可靠宣告；整個編譯單元有語法錯誤時不使用恢復語法樹猜測。入口發生此問題會失敗；依賴發生時回傳有診斷的部分結果。
- 路徑定位依 package／型別名稱與檔案路徑的對應。已解析的同檔案非 public 型別可定位；跨檔案、型別名與檔名不一致的非 public 宣告，可能無法定位，不會為此全面解析。
- 只探索出向宣告型別關係；不搜尋全專案反向引用、所有介面實作者、方法本文呼叫圖、Spring 執行期注入、反射、Lombok／annotation processor 生成成員或尚未存在的程式碼。
- 欄位關係不直接推論 UML 聚合或組合。AI 需要依生命週期與實作補讀再判斷。

## 讓 SOP 消費結果

1. 確認結束碼為 0、JSON 可讀、`schema_version` 為 1、入口存在且節點／邊符合上述契約。
2. 閱讀 scope、診斷與統計，區分成員摘要省略、探索預算截斷與無法確認的型別。
3. 依本次設計需要選擇來源位置閱讀；缺漏影響設計時，先縮小 source root、調整入口或做定點查找，必要時明確調整預算重跑。
4. 遇到已知布局、解析範圍或環境限制（例如跨檔案非 public 型別與檔名不一致、執行環境無法準備），必要來源仍可定位可讀時，記錄限制後改為定點閱讀。這是人工補讀，不能宣稱摘要解析成功，也不能全面掃描所有來源來補符號表。
5. 只有仍無法從專案確認且會影響設計的資訊，才一次向使用者詢問；必要來源仍無法取得時回報缺項與未完成範圍。非零結束碼時不把空輸出當成「專案沒有既有類別」。
