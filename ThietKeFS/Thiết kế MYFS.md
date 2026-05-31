# **Thiết kế MYFS**

## **I. Phân tích Kiến trúc Tổng thể**

Hệ thống lưu trữ sẽ vận hành dựa trên cơ chế phân mảnh thông tin, yêu cầu hai thành phần vật lý phải kết nối đồng thời:

* **File MyFS.DRI (Lưu trên Cloud disk):** Chứa Data Area (nội dung tập tin), Metadata của các tập tin không quan trọng (kích thước \> 100MB), Bảng quản lý phân mảnh FAT, và Header chứa thông tin ràng buộc thiết bị.  
* **File Meta.KEY (Lưu trên Removable disk):** Chứa phần Metadata đã bị mã hóa của các tập tin quan trọng (kích thước ≤ 100MB).

Việc tách rời này giúp giảm thiểu rủi ro ngay cả khi MyFS.DRI bị lộ. Hệ thống quản lý tối đa 100 tập tin, cấu trúc phẳng (không thư mục), dung lượng mỗi file tối đa 4GB. Do không yêu cầu tối ưu tốc độ truy xuất, ta sẽ đánh đổi hiệu năng để tăng cường tối đa tính năng bảo mật mật mã và toàn vẹn dữ liệu.

## **II. Cấu trúc Tổ chức Dữ liệu (Volume Design)**

Cấu trúc bên trong file MyFS.DRI được chia thành các phân vùng:

1. **Superblock/Volume Header:** Chứa Magic Number định dạng MyFS. Lưu thông tin định danh của máy tính (PC Binding). Ta có thể trích xuất các thông số phần cứng như MAC Address, CPU ID, hoặc Motherboard Serial, sau đó băm (Hash) và lưu tại đây để làm đối chiếu khi chạy.  
2. **Metadata Table:** Thiết kế thành mảng có tối đa 100 entry. Chỉ metadata của các file \> 100MB nằm ở đây. Với các file ≤ 100MB, entry tương ứng trong MyFS.DRI chỉ chứa con trỏ, dữ liệu thực sự nằm ở Removable disk và được mã hóa.  
   Mỗi entry có cấu trúc:  
   * FileName (char\[255\])  
   * OriginalPath (char\[512\]): Lưu đường dẫn gốc hỗ trợ chức năng trả về chỗ cũ khi Export  
   * Attributes: Các thuộc tính tệp hệ thống, ẩn, chỉ đọc,...  
   * Size, StartBlock, StatusFlag (Đang tồn tại/Đã xóa).  
3. **File Allocation Table (FAT):** Một mảng các số nguyên lưu trữ ID của block tiếp theo, giải quyết triệt để vấn đề phân mảnh dữ liệu mà không cần nhúng vào từng block.  
4. **Data Area:** Chia không gian thành các Block cố định (ví dụ 4KB hoặc 8KB). Cấp phát dựa trên chỉ mục từ bảng FAT.

## **III. Giải pháp cho các Chức năng Cốt lõi**

### **1\. Quản lý Mật khẩu & Truy cập (Đáp ứng B2, B8)**

* **Mật khẩu MyFS:** Không lưu plaintext. Trong thiết kế báo cáo, hệ thống lưu giá trị PBKDF2-HMAC-SHA256 từ mật khẩu và Global\_Salt để kiểm tra khi đăng nhập. Dùng Python thư viện là hashlib hoặc hashlib.pbkdf2\_hmac   
* **Mật khẩu động (Dynamic Password):** Chương trình lưu dynamic\_key trong Meta.KEY. Khi khởi chạy, hệ thống lấy ngày hiện tại theo dạng YYYYMMDD, tính SHA-256(dynamic\_key \+ YYYYMMDD), sau đó lấy 6 ký tự đầu làm mã động để người dùng nhập. Cách này đơn giản hơn TOTP chuẩn nhưng vẫn đáp ứng yêu cầu có mật khẩu thay đổi theo thời gian. Nếu dùng C/C++ có thể lấy ngày bằng time.h rồi tự ghép chuỗi trước khi băm. Nếu dùng Python có thể dùng datetime và hashlib để tính nhanh hơn. .

### **2\. Mã hóa nội dung tập tin (Đáp ứng B4, B5)**

* **Không lưu mật khẩu file:** Mỗi file có mật khẩu riêng, không được lưu trên hệ thống. Khi cần đọc/xuất, người dùng phải nhập đúng mật khẩu.  
* **Tính ngẫu nhiên của bản mã:** Để đảm bảo cùng một nội dung và cùng một mật khẩu nhưng ra các bản mã có chiều dài và nội dung khác nhau, ta áp dụng thuật toán AES-256-CBC.  
* **Cách làm:** Sinh ngẫu nhiên một Initialization Vector (IV). Tiếp đó, nối (append) một đoạn Byte ngẫu nhiên (Random Padding) có chiều dài ngẫu nhiên vào cuối plaintext trước khi mã hóa. Chiều dài sau mã hóa sẽ bị thay đổi và cấu trúc block thay đổi theo từng lần chạy.

### **3\. Cơ chế Xóa & Phục hồi (Đáp ứng B7, A3)**

* **Xóa thường (Soft-delete):** Chỉ cập nhật cờ StatusFlag \= DELETED trong Metadata. Các Data Block của tập tin vẫn được giữ nguyên. Khi cần phục hồi, chỉ việc quét Metadata và lật lại cờ StatusFlag (tỷ lệ thành công cao nếu chưa có file mới ghi đè).  
* **Xóa vĩnh viễn (Wipe):** Thực hiện ghi đè toàn bộ các block dữ liệu bằng byte 0x00 (Zero-fill) hoặc dữ liệu rác (Random bytes) ngẫu nhiên nhiều lần, sau đó mới cập nhật Metadata và giải phóng bảng FAT. Việc này đảm bảo không công cụ nào có thể phục hồi.

### **4\. Tự bảo vệ & Tự khôi phục chương trình (Anti-tamper \- B10)**

* Khi chương trình được build, hệ thống sinh một giá trị hash chuẩn của file thực thi và lưu kèm trong một file cấu hình hoặc file backup đi cùng. Đây là phương án triển khai chính, không chèn hash hay payload trực tiếp vào file thực thi. Nếu dùng C/C++ thì có thể băm chính file .exe hoặc ELF sau khi build. Nếu dùng Python thì có thể băm file .py hoặc file .exe tạo bởi PyInstaller.  
* Mỗi khi khởi chạy, chương trình tự đọc file thực thi hiện tại, tính lại hash và so sánh với giá trị chuẩn. Nếu khác nhau thì chương trình dừng chạy hoặc khôi phục từ file backup sạch đi kèm. Trong C/C++ có thể lấy đường dẫn executable rồi tự đọc file đó. Trong Python có thể kiểm tra file script hiện tại hoặc file đóng gói.  
* Xử lý tự khôi phục: Trong phương án triển khai ban đầu, chương trình ưu tiên dừng chạy và thông báo lỗi. Nếu còn thời gian, có thể bổ sung chức năng chép đè lại từ file backup sạch đi kèm.

## **IV. SƠ ĐỒ PHÂN VÙNG TỔ CHỨC DỮ LIỆU**

Hệ thống được chia tách vật lý thành 2 cấu trúc độc lập trên 2 thiết bị lưu trữ:

### **1\. Cấu trúc file Meta.KEY (Trên Removable Disk)**

File này chứa phần metadata quan trọng, bắt buộc phải được mã hóa toàn bộ.

| 1\. KEY HEADER | 2\. ENCRYPTED METADATA TABLE |
| :---- | :---- |
| (IV, Salt giải mã) | (Mảng cố định gồm 100 Entries cho file ≤ 100MB) |

### **2\. Cấu trúc file MyFS.DRI (Trên Cloud Disk)**

File này lưu trữ thông tin cấu hình volume, metadata của file lớn, bảng phân mảnh FAT và dữ liệu thô.

| 1\. VOLUME HEADER | 2\. PLAIN METADATA | 3\. BẢNG FAT | 4\. DATA AREA |
| :---- | :---- | :---- | :---- |
| (Magic, PC-Binding) | (Files \> 100MB) | (Mảng uint32\_t) | (Cấu trúc Data Blocks) |

## **V. CHI TIẾT CÁC TRƯỜNG THÔNG TIN TRONG TỪNG PHÂN VÙNG**

### **1\. Chi tiết các trường trong file Meta.KEY (Removable Disk)**

Phân vùng này quản lý thông tin của tối đa 100 tập tin quan trọng (kích thước ≤ 100MB).

| Phân vùng con | Tên trường | Kiểu dữ liệu | Kích thước | Mô tả chi tiết |
| :---- | :---- | :---- | :---- | :---- |
| **1\. Key Header** | Magic\_Key | char\[\] | 4 Bytes | Chuỗi nhận diện định dạng file ("MKEY"). |
|  | Global\_Salt | byte\[\] | 16 Bytes | Chuỗi muối dùng để băm/khớp mật khẩu truy cập MyFS. |
|  | Master\_IV | byte\[\] | 16 Bytes | Vector khởi tạo (IV) dùng để giải mã Phân vùng 2\. |
| **2\. Encrypted Metadata Table** (Mã hóa AES-256) | File\_Name | char\[\] | 256 Bytes | Tên của tập tin khi được đưa vào MyFS. |
|  | Original\_Path | char\[\] | 512 Bytes | Đường dẫn thư mục gốc để phục vụ tính năng Export về đúng vị trí cũ. |
|  | File\_Attributes | uint32\_t | 4 Bytes | Các thuộc tính hiện hữu của file (Đọc ghi, ẩn, hệ thống...). |
|  | File\_Size | uint64\_t | 8 Bytes | Kích thước thực tế của tập tin. Hỗ trợ loại bỏ Random Padding khi giải mã. |
|  | Start\_Block | uint32\_t | 4 Bytes | Chỉ số (ID) của Block bắt đầu vùng dữ liệu trong file MyFS.DRI. |
|  | Encryption\_IV | byte\[\] | 16 Bytes | IV riêng biệt của từng file. Đảm bảo cùng nội dung/mật khẩu nhưng bản mã khác nhau. |
|  | File\_Hash | byte\[\] | 32 Bytes | Mã SHA-256 của file gốc nhằm kiểm tra tính toàn vẹn dữ liệu và kiểm chứng mật khẩu. |
|  | Status\_Flag | uint8\_t | 1 Byte | Trạng thái file: 0x01 (Tồn tại), 0x02 (Xóa thường), 0x03(Xóa vĩnh viễn) |

### **2\. Chi tiết các trường trong file MyFS.DRI (Cloud Disk)**

#### **Phân vùng 1: Volume Header (Siêu khối / Superblock)**

Chứa thông tin cấu hình volume và băm để ràng buộc thiết bị, xác thực hệ thống.

| Tên trường thông tin | Kiểu dữ liệu | Kích thước | Mô tả chi tiết |
| :---- | :---- | :---- | :---- |
| Magic\_DRI | char\[\] | 4 Bytes | Chuỗi ký tự nhận diện hệ thống file ("MYFS"). |
| Block\_Size | uint32\_t | 4 Bytes | Kích thước quy định của một Block dữ liệu (Ví dụ: 4KB). |
| Total\_Blocks | uint32\_t | 4 Bytes | Tổng số lượng Block dữ liệu được cấp phát. |
| PC\_Binding\_Hash | byte\[\] | 32 Bytes | Mã SHA-256 định danh phần cứng máy tính tạo file. Dùng để kiểm tra bản quyền. |
| Password\_Hash | byte\[\] | 32 Bytes | Mã SHA256(Mật\_khẩu\_MyFS \+ Global\_Salt) kiểm tra quyền truy cập. |

#### **Phân vùng 2: Plain Metadata Table (Bảng quản lý file không quan trọng)**

File \> 100MB được lưu thông tin dạng Plaintext. Cấu trúc phẳng gồm tối đa 100 entries.

| Tên trường thông tin | Kiểu dữ liệu | Kích thước | Mô tả chi tiết |
| :---- | :---- | :---- | :---- |
| File\_Name | char\[\] | 256 Bytes | Tên tập tin lớn (\> 100MB). |
| Original\_Path | char\[\] | 512 Bytes | Đường dẫn gốc trên máy tính phục vụ Export. |
| File\_Attributes | uint32\_t | 4 Bytes | Thuộc tính tệp tin từ hệ thống máy tính. |
| File\_Size | uint64\_t | 8 Bytes | Kích thước tập tin (từ 100MB đến tối đa 4GB). |
| Start\_Block | uint32\_t | 4 Bytes | Chỉ số Block bắt đầu lưu dữ liệu. |
| Status\_Flag | uint8\_t | 1 Byte | Trạng thái file: 0x01 (Active), 0x02 (Soft Deleted). |

#### **Phân vùng 3: File Allocation Table (FAT)**

Là một mảng các số nguyên uint32\_t. Mảng này có số phần tử bằng Total\_Blocks. Giá trị tại FAT\[i\] chính là ID của block tiếp theo. Dùng để nối chuỗi các block bị phân mảnh lại với nhau một cách an toàn mà không làm thay đổi kích thước Data Block thô.

#### **Phân vùng 4: Data Area (Vùng chứa dữ liệu)**

Phân vùng này chiếm phần lớn dung lượng file, chia thành mảng các Block kích thước cố định.

| Thành phần dữ liệu | Trạng thái lưu trữ | Mô tả chi tiết |
| :---- | :---- | :---- |
| Các khối thuộc File ≤ 100MB | Mã hóa hoàn toàn | Dữ liệu thô bên trong đã bị mã hóa bằng thuật toán AES-256 kết hợp với Encryption\_IV riêng. Nếu bị xóa vĩnh viễn (Hard delete), toàn bộ block này bị ghi đè bằng 0x00. |
| Các khối thuộc File \> 100MB | Dữ liệu thô (Plaintext) | Lưu trữ dữ liệu thô nguyên bản của tập tin lớn, không thực hiện mã hóa bảo mật. |

## **VI. THIẾT KẾ CHI TIẾT BẢNG FAT VÀ CÁCH HOẠT ĐỘNG**

Bảng FAT (File Allocation Table) thực chất là một mảng một chiều lưu trữ giá trị ID của Block tiếp theo. Bảng này giúp hệ thống quản lý phân mảnh dữ liệu mà không cần phải nhúng thông tin liên kết vào từng Data Block.

### **1\. Quy ước các Trạng thái trong FAT**

| Giá trị tại FAT\[i\] | Ý nghĩa Trạng thái |
| :---- | :---- |
| 0x00000000 (FAT\_FREE) | Block hiện đang trống, chưa có dữ liệu. |
| ID Của Block Kế Tiếp | Block này chứa dữ liệu, và block tiếp theo của tập tin nằm ở ID này. |
| 0xFFFFFFFF (FAT\_EOF) | Block cuối cùng của một tập tin (End of File). |
| 0xFFFFFFFE (FAT\_BAD) | Block bị hỏng, không được phép ghi đè. |

### **2\. Minh họa Hoạt động Cấp phát và Quản lý Phân mảnh**

Giả sử ta cần lưu trữ một File có kích thước tương đương 3 Blocks. Tuy nhiên, trên đĩa hiện tại các block liền kề đã bị chiếm (ví dụ Block 1 và Block 3 đang chứa File cũ), FAT sẽ nối các block trống lại với nhau.

| Chỉ số mảng (Block ID) | Giá trị lưu tại FAT\[ID\] | Trạng thái/Liên kết |
| :---- | :---- | :---- |
| Block 0 | 2 | (Start\_Block) \-\> Trỏ tới Block 2 |
| Block 1 | 0xFFFFFFFF (EOF) | Thuộc về một file khác, đã kết thúc. |
| Block 2 | 4 | Trỏ tới Block 4 |
| Block 3 | 0x00000000 (FREE) | Đang trống, có thể cấp phát sau. |
| Block 4 | 0xFFFFFFFF (EOF) | (End\_Block) Tập tin kết thúc tại đây. |

### **3\. Mô tả Luồng vận hành (Workflow)**

1. **Quy trình Thêm file mới (Import):** Hệ thống tính toán kích thước file để suy ra số lượng Block cần thiết. Sau đó, nó quét toàn bộ bảng FAT tìm các vị trí có giá trị FAT\_FREE. Tại mỗi vị trí tìm được, nó ghi đè giá trị bằng ID của block trống tiếp theo, tạo thành một chuỗi liên kết. Block trống cuối cùng được gán giá trị FAT\_EOF. Vị trí block đầu tiên được lấy làm Start\_Block lưu vào Metadata.  
2. **Quy trình Đọc/Xuất file (Export):** Hệ thống mở Metadata lấy giá trị Start\_Block. Chương trình nhảy đến mảng FAT tại vị trí Start\_Block để xem ID của Block tiếp theo. Hệ thống đọc dữ liệu thô tại Block hiện tại, sau đó nhảy đến Data Block có ID vừa đọc được. Quá trình lặp lại tuần tự đến khi tra cứu thấy giá trị FAT\_EOF thì ngừng, ghép các mảnh data lại và cắt bỏ phần byte ngẫu nhiên (dựa vào File\_Size) để trả ra file hoàn chỉnh.  
3. **Quy trình Xóa vĩnh viễn (Wipe / Hard Delete):** Từ Start\_Block, hệ thống duyệt bảng FAT để biết chính xác những block nào đang chứa dữ liệu của file. Nó ghi đè chuỗi byte 0x00 (hoặc byte rác) xuống từng block dữ liệu thô tương ứng. Sau khi ghi đè hoàn tất, nó sẽ cập nhật lại giá trị các ô FAT này thành FAT\_FREE để thu hồi không gian đĩa. Cuối cùng, thông tin trong Metadata bị xóa vĩnh viễn.