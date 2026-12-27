# UML 轉譯規範

## Rule 1 - 公開簽名照圖撰寫
- 類別名稱、公開方法名稱、參數型別與順序、回傳型別都與圖一致
- 圖上的泛型 `List~Order~` 寫成 Java 的 `List<Order>`
- 🆕、✏️、❌ 只表示變動，不屬於名稱或簽名

### Good Example
- 圖上是 `+exportOrders(LocalDate from, LocalDate to) String`，程式碼的方法名、參數型別與順序、回傳型別完全對應
```java
public class ReportService {
    public String exportOrders(LocalDate from, LocalDate to) {
        // ...
    }
}
```

### Bad Example
- 圖上是 `+exportOrders(LocalDate from, LocalDate to) String`，程式碼卻改了方法名，並把兩個參數合併成新型別 `DateRange`
```java
public class ReportService {
    public String export(DateRange range) {
        // ...
    }
}
```

## Rule 2 - 關係依箭頭種類落地
- 每條關係的寫法依下表：

| 關係 | 圖上語法 | Java 寫法 |
|---|---|---|
| 繼承 | `Parent <\|-- Child` | `class Child extends Parent` |
| 實作 | `Interface <\|.. Impl` | `class Impl implements Interface` |
| 組合 | `Whole *-- Part` | Whole 有 Part 欄位；Part 在 Whole 內部建立，不從外部傳入 |
| 聚合 | `Whole o-- Part` | Whole 有 Part 欄位；由建構子注入 |
| 關聯 | `A --> B` | A 有 B 欄位；由建構子或 setter 設定 |
| 依賴 | `A ..> B` | B 只出現在 A 的方法參數、回傳值或區域變數，不成為欄位 |

### Good Example
- 訂單匯出報表：`CsvReportExporter` 用 `implements`；`ReportService` 的 exporter 與 repository 是聚合，由建構子注入；`Order` 的明細是組合，在 `Order` 內部建立；`ReportExporter` 對 `Order` 是依賴，只出現在參數
```java
public class CsvReportExporter implements ReportExporter {
    @Override
    public String export(List<Order> orders) {
        // ...
    }
}

public class ReportService {
    private final ReportExporter exporter;
    private final OrderRepository repository;

    public ReportService(ReportExporter exporter, OrderRepository repository) {
        this.exporter = exporter;
        this.repository = repository;
    }
}

public class Order {
    private final List<OrderItem> items = new ArrayList<>();

    // 既有方法：OrderItem 由 Order 內部建立
    public void addItem(Product product, int quantity) {
        items.add(new OrderItem(product, quantity));
    }
}
```

### Bad Example
- 圖上 `ReportService o-- ReportExporter` 是聚合，程式碼卻在建構子內 `new CsvReportExporter()`，實際成了組合，呼叫端無法替換成其他格式
```java
public class ReportService {
    private final ReportExporter exporter;

    public ReportService() {
        this.exporter = new CsvReportExporter();
    }
}
```

### Bad Example
- 圖上 `PdfRenderer ..> Invoice` 是依賴，程式碼卻把 `Invoice` 存成欄位，變成關聯
```java
public class PdfRenderer {
    private Invoice invoice;

    public byte[] render(Invoice invoice) {
        this.invoice = invoice;
        // ...
    }
}
```

## Rule 3 - 多重性反映在型別上
- 依關係另一端的多重性決定欄位型別：

| 多重性 | Java 寫法 |
|---|---|
| 未標示或 `1` | 單一參考，建構時以 `Objects.requireNonNull` 檢查 |
| `0..1` | 單一參考，欄位可為 null，對外的 getter 回傳 `Optional` |
| `1..*`、`*` | 集合型別，例如 `List` |

### Good Example
- `Order "1" *-- "1..*" OrderItem` 寫成 `List<OrderItem>`；`ReportService` 對 exporter 與 repository 未標多重性，視為 `1`，建構時檢查非 null
```java
public class Order {
    private final List<OrderItem> items = new ArrayList<>();
}

public class ReportService {
    private final ReportExporter exporter;
    private final OrderRepository repository;

    public ReportService(ReportExporter exporter, OrderRepository repository) {
        this.exporter = Objects.requireNonNull(exporter);
        this.repository = Objects.requireNonNull(repository);
    }
}
```

### Bad Example
- 圖上 `Course "1" o-- "*" Student`，程式碼卻只有單一欄位，一門課只能放一位學生
```java
public class Course {
    private Student student;
}
```

## Rule 4 - annotation 對應語言構造
- `<<interface>>` 寫成 `interface`
- `<<abstract>>` 寫成 `abstract class`
- `<<enumeration>>` 寫成 `enum`

### Good Example
- `ReportExporter` 標 `<<interface>>`，寫成 Java interface
```java
public interface ReportExporter {
    String export(List<Order> orders);
}
```

### Bad Example
- 圖上 `PaymentGateway` 是 `<<interface>>`、`PaymentStatus` 是 `<<enumeration>>`，程式碼卻寫成具體類別與字串常數
```java
public class PaymentGateway {
    public String charge(Money amount) {
        return PaymentStatus.SUCCESS;
    }
}

public class PaymentStatus {
    public static final String SUCCESS = "SUCCESS";
    public static final String FAILED = "FAILED";
}
```

## Rule 5 - 可見性照圖
- 圖上的 `+`、`-`、`#`、`~` 分別寫成 `public`、`private`、`protected`、package-private
- 不放寬（例如 private 改 public），也不收緊（例如 public 改 private）

### Good Example
- 圖上 `-ReportExporter exporter` 寫成 `private`，`+exportOrders(...)` 寫成 `public`
```java
public class ReportService {
    private final ReportExporter exporter;

    public String exportOrders(LocalDate from, LocalDate to) {
        // ...
    }
}
```

### Bad Example
- 為了讓測試能直接替換，把圖上 private 的 `exporter` 改成 public 且非 final
```java
public class ReportService {
    public ReportExporter exporter;
}
```

## Rule 6 - 只在 private 範圍內自由新增
- 可以新增圖上沒有的：
  - private 方法、private 欄位
  - private 巢狀 helper 類別（例如 `private static class`）
  - 建構子：用來完成 Rule 2 的注入或初始化狀態，不算新增公開成員
- 不可以新增：公開成員、頂層類別
- 測試類別不畫在圖上，可以依需要新增或修改，不算偏離

### Good Example
- `CsvReportExporter` 新增 private helper 方法 `toRow` 與 private 巢狀類別 `CsvRow`，對外介面仍只有圖上的 `export`
```java
public class CsvReportExporter implements ReportExporter {
    private final String delimiter;

    public CsvReportExporter(String delimiter) {
        this.delimiter = delimiter;
    }

    @Override
    public String export(List<Order> orders) {
        StringBuilder sb = new StringBuilder();
        for (Order order : orders) {
            sb.append(toRow(order).join(delimiter)).append('\n');
        }
        return sb.toString();
    }

    private CsvRow toRow(Order order) {
        // ...
    }

    private static class CsvRow {
        private final List<String> cells = new ArrayList<>();

        String join(String delimiter) {
            return String.join(delimiter, cells);
        }
    }
}
```

### Bad Example
- 圖上沒有的公開方法 `toJson()` 與頂層類別 `CsvEscaper` 被順手加進來
```java
public class CsvReportExporter implements ReportExporter {
    public String toJson(List<Order> orders) {
        // ...
    }
}

public class CsvEscaper {
    public static String escape(String value) {
        // ...
    }
}
```

## Rule 7 - 既有類別只改圖上標示的成員
- 標為 ✏️ 的類別，只處理帶符號的成員與說明中寫到的內容；沒有符號的成員不動
- 沒有符號的類別完全不動
- 不順手改名、重排、重構其他成員

### Good Example
- 圖上 `Order` 只有 `+calculateTotal() Money 🆕` 帶符號，diff 只多了這個方法
```diff
 public class Order {
     private final List<OrderItem> items = new ArrayList<>();

     public void addItem(Product product, int quantity) {
         items.add(new OrderItem(product, quantity));
     }
+
+    public Money calculateTotal() {
+        return items.stream()
+                .map(OrderItem::getSubtotal)
+                .reduce(Money.ZERO, Money::add);
+    }
 }
```

### Bad Example
- 新增 `calculateTotal()` 的同時，把既有的 `addItem` 改名為 `add`，呼叫端全部要跟著改；也順手改了沒有符號的 `OrderItem`
```diff
 public class Order {
-    public void addItem(Product product, int quantity) {
+    public void add(Product product, int quantity) {
         items.add(new OrderItem(product, quantity));
     }
+
+    public Money calculateTotal() {
+        // ...
+    }
 }

 public class OrderItem {
-    public Money getSubtotal() {
+    public Money subtotal() {
```

## Rule 8 - 刪除前確認已經沒有引用
- 先改完引用它的程式碼，再以名稱搜尋整個專案，包含測試與設定檔；沒有其他引用才刪除。
- 同一類別中已經沒有引用的成員，可以和該類別的修改一起刪除，不必留到最後。
- 類別刪除時，連同只為它存在的檔案、測試與設定一起移除；不留下註解掉的程式碼或空檔案。
- 仍找到圖上沒有處理的引用時，屬於結構性偏離，不刪除，也不自行修改引用它的程式碼。

### Good Example
- `Order.printReport()` 移除後再搜尋一次，確認沒有引用才刪除檔案與它的測試
```text
1. 移除 Order.printReport()，它是唯一呼叫 LegacyReportPrinter 的地方。
2. 搜尋 LegacyReportPrinter：只剩類別本身與 LegacyReportPrinterTest。
3. 刪除 LegacyReportPrinter.java 與 LegacyReportPrinterTest.java。
```

### Bad Example
- 先刪除類別，再為了通過編譯去改圖上沒有的 `AdminController`
```text
1. 刪除 LegacyReportPrinter.java。
2. 編譯失敗：AdminController 仍在使用。
3. 直接移除 AdminController 的列印功能，讓編譯通過。
```

## Rule 9 - 檔案位置與命名照專案結構
- 新類別放在專案中同層級類別所在的目錄
- 檔名、package 命名照專案既有慣例

### Good Example
- 專案已有 `service/`、`repository/`、`export/` 分層，新類別依職責放入對應目錄
```text
src/main/java/com/shop/
├── order/
│   ├── Order.java                 ← 修改
│   └── OrderItem.java
├── repository/
│   └── OrderRepository.java
├── export/
│   ├── ReportExporter.java        ← 新增
│   └── CsvReportExporter.java     ← 新增
└── service/
    └── ReportService.java         ← 新增
```

### Bad Example
- 專案的 service 都放在 `service/`，新的 `ReportService` 卻放進 `utils/`，exporter 也和它擠在同一個檔案
```text
src/main/java/com/shop/
├── service/
│   └── OrderService.java
└── utils/
    └── ReportService.java         ← 內含 ReportExporter 與 CsvReportExporter
```

## Rule 10 - 圖上未畫成類別的型別使用既有型別
- 圖上出現但沒有畫成類別的型別（例如 `Money`、`LocalDate`），必須使用專案或標準函式庫中已有的型別
- 找不到對應型別時視為偏離，依 Rule 11 或 Rule 12 處理

### Good Example
- `Money` 在專案的 `com.shop.common` 已存在，直接 import 使用；`LocalDate` 使用 `java.time.LocalDate`
```java
import com.shop.common.Money;
import java.time.LocalDate;
```

### Bad Example
- 專案中找不到 `Money`，就自行新建一個頂層類別，沒有經過核准
```java
package com.shop.order;

public class Money {
    private final BigDecimal amount;
    // ...
}
```

## Rule 11 - 結構性偏離不自行寫入
- 結構性偏離指圖上沒有標示的以下任一情況：
  - 新增或刪除頂層類別
  - 新增或刪除關係
  - 改變關係種類（例如聚合改組合、依賴改關聯）
  - 改變繼承或實作結構
- 發現需要結構性偏離時，停止撰寫，不寫出偏離的程式碼
- 記下偏離內容（類別、圖上原本、需要改成、原因），提出類別圖修改，待使用者重新核准

### Good Example
- 撰寫 `ReportService` 時發現匯出日期需依使用者時區換算，需要新增對 `TimeZoneProvider` 的聚合；這是新增關係，停止撰寫並提出修改
```markdown
| 類別 | 圖上原本 | 需要改成 | 原因 |
|---|---|---|---|
| ReportService | 只聚合 ReportExporter、OrderRepository | 新增 `ReportService o-- TimeZoneProvider` | 日期範圍需依使用者時區換算，既有 TimeZoneProvider 提供此資訊 |
```

### Bad Example
- 發現需要時區資訊，直接新增欄位與建構子參數，沒有停下來；圖上看不到這條關係，使用者核准的設計與實際程式碼不同
```java
public class ReportService {
    private final ReportExporter exporter;
    private final OrderRepository repository;
    private final TimeZoneProvider timeZoneProvider;

    public ReportService(ReportExporter exporter,
                         OrderRepository repository,
                         TimeZoneProvider timeZoneProvider) {
        // ...
    }
}
```

## Rule 12 - 簽名偏離記錄後繼續
- 簽名偏離指公開簽名的調整：參數型別、回傳型別、方法名稱、新增公開方法
- 簽名偏離可以寫入程式碼並繼續開發，但每一項都要記錄，回報開發結果時列出
- 紀錄欄位：類別、圖上原本、實際寫成、原因

### Good Example
- 專案中沒有 `Money`，`calculateTotal()` 改回傳 `BigDecimal`，記錄後繼續
```markdown
| 類別 | 圖上原本 | 實際寫成 | 原因 |
|---|---|---|---|
| Order | `+calculateTotal() Money` | `+calculateTotal() BigDecimal` | 專案中沒有 Money 型別，金額一律使用 BigDecimal |
```

### Bad Example
- 回傳型別已從 `Money` 改成 `BigDecimal`，回報時卻寫「與類別圖無差異」
```markdown
## 開發結果
- 實作順序：ReportExporter → CsvReportExporter → Order → ReportService
- 與類別圖的差異：無
```
