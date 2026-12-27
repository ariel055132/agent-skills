# UML 標記規範

## Rule 1 - 關係箭頭符合關係種類
- 每條關係線的語法，必須對應類別設計中判定的關係種類
- 對照表：

| 關係 | 語法 | 意義 |
|---|---|---|
| 繼承 | `Parent <\|-- Child` | Child is-a Parent |
| 實作 | `Interface <\|.. Impl` | Impl 實作 Interface |
| 組合 | `Whole *-- Part` | Part 的生命週期由 Whole 擁有 |
| 聚合 | `Whole o-- Part` | Whole 長期持有 Part，但 Part 由外部建立 |
| 關聯 | `A --> B` | A 長期知道 B，沒有擁有關係 |
| 依賴 | `A ..> B` | A 只在方法參數、回傳值或區域變數中用到 B |

### Good Example
- 訂單匯出報表：CsvReportExporter 實作介面用虛線空心三角；ReportService 持有由外部注入的 exporter 用聚合；Order 擁有自己的明細用組合；ReportExporter 只在參數中用到 Order 用依賴
```mermaid
classDiagram
    ReportExporter <|.. CsvReportExporter
    ReportService o-- ReportExporter
    Order "1" *-- "1..*" OrderItem
    ReportExporter ..> Order
```

### Bad Example
- `CsvReportExporter` 是實作 `ReportExporter` 介面，卻用了繼承的實線 `<|--`
```mermaid
classDiagram
    ReportExporter <|-- CsvReportExporter
```

### Bad Example
- `PdfRenderer` 只在 `render(Invoice invoice)` 的參數中用到 `Invoice`，卻畫成關聯 `-->`，讀圖的人會以為 `PdfRenderer` 有一個 `Invoice` 欄位
```mermaid
classDiagram
    PdfRenderer --> Invoice
```

## Rule 2 - 介面、抽象類別、列舉用 annotation 標示
- 介面標 `<<interface>>`，抽象類別標 `<<abstract>>`，列舉標 `<<enumeration>>`
- annotation 寫在類別本體的第一行
- 一般類別不加 annotation

### Good Example
- `ReportExporter` 是介面，一眼就能和實作類別區分
```mermaid
classDiagram
    class ReportExporter {
        <<interface>>
        +export(List~Order~ orders) String
    }
    class CsvReportExporter {
        -String delimiter
        +export(List~Order~ orders) String
    }
    ReportExporter <|.. CsvReportExporter
```

### Bad Example
- `PaymentGateway` 是介面、`PaymentStatus` 是列舉，畫出來卻和一般類別長得一樣，實作時會被當成具體類別
```mermaid
classDiagram
    class PaymentGateway {
        +charge(Money amount) PaymentStatus
    }
    class PaymentStatus {
        SUCCESS
        FAILED
    }
```

## Rule 3 - 成員寫出完整簽名
- 屬性格式：`可見性 型別 名稱`
- 方法格式：`可見性 名稱(型別 參數, ...) 回傳型別`；沒有回傳值時寫 `void`
- 可見性符號：

| 符號 | 可見性 |
|---|---|
| `+` | public |
| `-` | private |
| `#` | protected |
| `~` | package / internal |

- 抽象方法在簽名後加 `*`，靜態成員在簽名後加 `$`

### Good Example
- 每個成員都看得出可見性、型別與回傳值，實作時不需要猜
```mermaid
classDiagram
    class ReportService {
        -ReportExporter exporter
        -OrderRepository repository
        +exportOrders(LocalDate from, LocalDate to) String
    }
```

### Bad Example
- 屬性沒有型別與可見性，方法沒有參數型別與回傳型別，P3 實作時只能自己猜 `save` 回傳什麼
```mermaid
classDiagram
    class Customer {
        name
        email
        save(data)
    }
```

## Rule 4 - 泛型用波浪號
- 泛型寫成 `List~Order~`、`Map~String, Order~`
- 不寫 `<>`；Mermaid 會把 `<...>` 當成 HTML 標籤，型別可能消失或渲染失敗

### Good Example
- 回傳型別與屬性都用 `~` 表示泛型
```mermaid
classDiagram
    class OrderRepository {
        +findByDateRange(LocalDate from, LocalDate to) List~Order~
    }
    class Order {
        -List~OrderItem~ items
    }
```

### Bad Example
- 用 `<>` 寫泛型，渲染後只剩 `List items`，看不出裝的是什麼
```mermaid
classDiagram
    class Cart {
        -List<CartItem> items
        +getItems() List<CartItem>
    }
```

## Rule 5 - 只畫對設計有意義的成員
- 要畫：
  - 公開成員
  - 其他類別協作時會用到的成員
  - 對設計有意義的 private 狀態：承載關係的欄位（組合、聚合、關聯的另一端），或會決定類別行為的狀態欄位
- 不畫：private helper 方法、快取、暫存變數、log 等實作細節

### Good Example
- `CsvReportExporter` 的 `delimiter` 決定輸出格式，`ReportService` 的兩個 private 欄位承載聚合關係，都畫出來；內部拼字串的 helper 不畫
```mermaid
classDiagram
    class CsvReportExporter {
        -String delimiter
        +export(List~Order~ orders) String
    }
    class ReportService {
        -ReportExporter exporter
        -OrderRepository repository
        +exportOrders(LocalDate from, LocalDate to) String
    }
```

### Bad Example
- 把快取、logger、helper 方法全畫上去，使用者要在實作細節裡找設計重點
```mermaid
classDiagram
    class ProductService {
        -Map~String, Product~ cache
        -Logger logger
        -int retryCount
        +findProduct(String id) Product
        -buildCacheKey(String id) String
        -logMiss(String id) void
        -sleepBeforeRetry() void
    }
```

## Rule 6 - 既有類別只畫用到與改到的成員
- 既有類別只畫兩種成員：新設計會呼叫或引用的成員，以及這次要新增、修改或刪除的成員
- 要刪除的類別只畫目前仍被使用的公開成員，以及指向它的關係
- 測試類別不畫；要一起修改或刪除的測試，寫在提案的變動摘要
- 其餘既有成員不展開

### Good Example
- 既有的 `OrderItem` 只畫被 `Order.calculateTotal()` 用到的 `getSubtotal()`；既有的 `Order` 只畫承載組合關係的 `items` 與這次新增的 `calculateTotal()`
```mermaid
classDiagram
    class Order["✏️ Order"]:::changed {
        -List~OrderItem~ items
        +calculateTotal() Money 🆕
    }
    class OrderItem {
        +getSubtotal() Money
    }
    Order "1" *-- "1..*" OrderItem
```

### Bad Example
- 新功能只用到 `User.getEmail()`，卻把既有 `User` 的所有成員展開，新類別 `WelcomeMailer` 被淹沒在圖的角落
```mermaid
classDiagram
    class User {
        -long id
        -String name
        -String email
        -String passwordHash
        -LocalDate birthday
        -Address address
        -List~Role~ roles
        +getId() long
        +getName() String
        +getEmail() String
        +changePassword(String raw) void
        +addRole(Role role) void
        +removeRole(Role role) void
    }
    class WelcomeMailer {
        +send(User user) void
    }
    WelcomeMailer ..> User
```

## Rule 7 - 多對一以上的關係標多重性
- 關係中任一端是「多」時，兩端都要標多重性
- 寫法：`A "1" *-- "1..*" B`
- 常用值：`1`、`0..1`、`1..*`、`*`

### Good Example
- 一張訂單有一到多筆明細，兩端都標出來
```mermaid
classDiagram
    Order "1" *-- "1..*" OrderItem
```

### Bad Example
- 沒標多重性，看不出一個 `Course` 有一位還是多位 `Student`，實作時不知道該用單一欄位還是集合
```mermaid
classDiagram
    Course o-- Student
```

## Rule 8 - 變動用同一組符號標在類別、成員與關係
- 🆕 新增、✏️ 修改、❌ 刪除。沒有符號的類別，以及 ✏️ 類別裡沒有符號的成員，都不變動。

| 位置 | 新增 | 修改 | 刪除 |
|---|---|---|---|
| 類別宣告 | `class A["🆕 A"]:::added` | `class A["✏️ A"]:::changed` | `class A["❌ A"]:::removed` |
| 修改類別的成員，寫在簽名最後 | `+total() Money 🆕` | `+total() Money ✏️` | `+total() Money ❌` |
| 關係，寫在標籤最前面 | `A --> B : 🆕` | 舊關係標 ❌，新關係標 🆕 | `A --> B : ❌` |

- 所有類別宣告都放在 `classDef` 之前；寫在它後面的 `:::added` 不會上色。
- 成員有 `*` 或 `$` 時，符號寫在它們前面：`+total() Money 🆕*`。
- 新增與刪除的類別，成員不逐一標示；新增的關係只有兩端都是既有類別時才標示。

### Good Example
- 看圖就知道 `Order` 多了什麼、改了什麼、少了什麼，以及 `LegacyReportPrinter` 會消失
```mermaid
classDiagram
    class ReportService["🆕 ReportService"]:::added {
        +exportOrders(LocalDate from, LocalDate to) String
    }
    class Order["✏️ Order"]:::changed {
        -List~OrderItem~ items
        +calculateTotal() Money 🆕
        +cancel(String reason) void ✏️
        +printReport() void ❌
    }
    class LegacyReportPrinter["❌ LegacyReportPrinter"]:::removed {
        +print(Order order) void
    }
    ReportService ..> Order
    Order ..> LegacyReportPrinter : ❌
```

### Bad Example
- 只標到類別，看不出 `Order` 的三個方法哪個是新的；要刪除的類別沒有畫出來
```mermaid
classDiagram
    class Order["✏️ Order"]:::changed {
        -List~OrderItem~ items
        +calculateTotal() Money
        +cancel(String reason) void
    }
```

### Bad Example
- 用 `+`、`-` 表示增減，會和 public、private 混淆，讀圖的人以為 `legacyNo` 是 private 欄位
```mermaid
classDiagram
    class Order {
        + calculateTotal() Money
        - legacyNo String
    }
```

### Bad Example
- 用 annotation 標狀態；Mermaid 每個類別只顯示第一個 annotation，`ReportExporter` 標了 `<<new>>` 就無法再顯示 `<<interface>>`
```mermaid
classDiagram
    class ReportExporter {
        <<new>>
        +export(List~Order~ orders) String
    }
```

## Rule 9 - 只有符號說不清楚的變動才附說明
- 以下情況用 `note for <類別名>` 說明：
  - ✏️ 成員改了什麼：行為、簽名或原名
  - 成員搬到哪個類別
  - 修改的類別沒有任何成員帶符號時，改了什麼
- 符號已經說明的新增與刪除不重複寫。
- 每個類別最多一則，多項之間用 `<br>` 換行。

### Good Example
- 只解釋 `cancel()` 改了什麼；`calculateTotal()` 是新增、`printReport()` 是刪除，看符號就知道
```mermaid
classDiagram
    class Order["✏️ Order"]:::changed {
        +calculateTotal() Money 🆕
        +cancel(String reason) void ✏️
        +printReport() void ❌
    }
    note for Order "✏️ cancel()：已出貨的訂單改為不可取消"
```

### Bad Example
- 說明重複了符號，真正需要解釋的 `cancel()` 反而沒有寫
```mermaid
classDiagram
    class Order["✏️ Order"]:::changed {
        +calculateTotal() Money 🆕
        +cancel(String reason) void ✏️
    }
    note for Order "修改：新增 calculateTotal()，修改 cancel()"
```
