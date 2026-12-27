# 骨架與範例的撰寫要求

## Rule 1 - 每份樣板在目標套件內成對存放
- 每份樣板由骨架與範例組成，都放在使用這份樣板的目標 Skill 套件的 `templates/`，不因載入了輔助 Skill 就把資源寫進輔助套件。
- 骨架命名為 `<name>.<ext>`，範例命名為 `<name>.example.<ext>`；兩者使用相同名稱與格式，副檔名依目標產物決定。

### Good Example
- 目標 Skill 使用類別圖，因此兩份 Mermaid 資源存放在該套件內。

```text
目標套件：plan-with-class-diagram/
骨架：plan-with-class-diagram/templates/class-diagram.mmd
範例：plan-with-class-diagram/templates/class-diagram.example.mmd
```

### Bad Example
- 將兩份資源拆放在不同套件，目標 Skill 無法透過自己的 templates/ 取得完整的一組。

```text
目標套件：plan-with-class-diagram/
骨架：plan-with-class-diagram/templates/class-diagram.mmd
範例：skill-form-template/templates/class-diagram.example.mmd
```

## Rule 2 - 檔案本身就是目標格式的內容
- 骨架直接呈現可複製改寫的產物結構；範例直接呈現完成內容。額外的操作說明與撰寫規則留在 SOP、Rule 或交付說明中。
- 不加入目標產物不需要的標題、說明段落或外層程式碼圍欄。若某段標題或圍欄本來就是目標文件的一部分，則保留。

### Good Example
- `.mmd` 的檔案內容直接使用 Mermaid 語法；下方圍欄僅用來展示檔案內容。

```text
classDiagram
    class {{class_name}} {
        +{{method_name}}()
    }
```

### Bad Example
- `.mmd` 檔案混入教學文字與 Markdown 包裝，無法直接作為類別圖內容使用。

````text
# 類別圖使用說明
請複製以下程式碼再修改：
```mermaid
classDiagram
    class {{class_name}}
```
````

## Rule 3 - 填位方式必須讓可變內容可辨識且可一致替換
- 使用能表達內容意義、可與固定文字區分的填位符號；相同符號表達相同內容，需要不同值時使用不同符號。
- 依使用者指定、既有格式或目標語法選擇寫法，不強制大小寫或單一符號慣例。只有骨架無法清楚表達的替換方式，才另外說明。
- 填位可代表單一值或一段內容；其位置必須容許替換後產生目標格式，例如字串、數值或多行成員需要不同的填入方式。

### Good Example
- 同一個服務名稱使用同一符號，數值位置則使用另一個有明確意義的符號。

```text
{
  "service": "{{service_name}}",
  "displayName": "{{service_name}}",
  "maxAttempts": {{max_attempts}}
}
```

### Bad Example
- 同一符號同時代表不同的內容，無法一致替換。

```text
{
  "service": "{{value}}",
  "maxAttempts": {{value}}
}
```

## Rule 4 - 範例必須是同組骨架完整且有效的一次填寫
- 範例使用具體資料填妥可變內容，保留骨架的固定結構；不能殘留待填符號，也不能增加骨架無法表達的必要結構。
- 新增、修改或沿用任一份檔案時，都檢查另一份是否仍與它一致；需要同步修正時一併完成。
- 以完整範例及必要的試填結果檢查目標格式。有適用且可用的解析工具時使用它；骨架中的填位符號不必在替換前就能被目標格式解析器接受。

### Good Example
- 範例填妥兩個位置，保留欄位與數值型別；試填後是有效 JSON。

骨架 `service-config.json`：

```text
{"service": "{{service_name}}", "maxAttempts": {{max_attempts}}}
```

範例 `service-config.example.json`：

```json
{"service": "checkout", "maxAttempts": 3}
```

### Bad Example
- 雖然 JSON 能解析，範例仍未展示服務名稱如何填入。

```json
{"service": "{{service_name}}", "maxAttempts": 3}
```
