USE eyewear_shop;
GO

INSERT INTO roles (name, description) VALUES
('admin', N'Quản trị viên hệ thống, có toàn quyền quản lý'),
('staff', N'Nhân viên vận hành, quản lý đơn hàng và sản phẩm'),
('customer', N'Khách hàng mua sắm trên website');
GO

INSERT INTO categories (parent_id, name, slug, description) VALUES
(NULL, N'Gọng kính cận nam', 'gong-kinh-can-nam', N'Gọng kính cận dành riêng cho nam giới'),
(NULL, N'Gọng kính cận nữ', 'gong-kinh-can-nu', N'Gọng kính cận dành riêng cho nữ giới'),
(NULL, N'Kính râm nam', 'kinh-ram-nam', N'Kính râm thời trang dành cho nam giới'),
(NULL, N'Kính râm nữ', 'kinh-ram-nu', N'Kính râm thời trang dành cho nữ giới'),
(NULL, N'Kính áp tròng', 'kinh-ap-trong', N'Kính áp tròng cận, loạn và thẩm mỹ'),
(NULL, N'Gọng kính trẻ em', 'gong-kinh-tre-em', N'Gọng kính an toàn dành cho trẻ em'),
(NULL, N'Kính thể thao', 'kinh-the-thao', N'Kính chuyên dụng cho hoạt động thể thao'),
(NULL, N'Kính chống ánh sáng xanh', 'kinh-chong-anh-sang-xanh', N'Kính lọc ánh sáng xanh bảo vệ mắt'),
(NULL, N'Kính đọc sách', 'kinh-doc-sach', N'Kính hỗ trợ đọc sách và làm việc gần'),
(NULL, N'Phụ kiện kính mắt', 'phu-kien-kinh-mat', N'Hộp đựng, khăn lau, dây đeo kính');
GO

INSERT INTO brands (name, slug, logo_url, description) VALUES
(N'Ray-Ban', 'ray-ban', '/uploads/brands/ray-ban.png', N'Thương hiệu kính mắt kinh điển của Mỹ'),
(N'Oakley', 'oakley', '/uploads/brands/oakley.png', N'Thương hiệu kính thể thao hàng đầu'),
(N'Gucci', 'gucci', '/uploads/brands/gucci.png', N'Thương hiệu thời trang cao cấp của Ý'),
(N'Prada', 'prada', '/uploads/brands/prada.png', N'Thương hiệu thời trang xa xỉ của Ý'),
(N'Tom Ford', 'tom-ford', '/uploads/brands/tom-ford.png', N'Thương hiệu thời trang cao cấp của Mỹ'),
(N'Oliver Peoples', 'oliver-peoples', '/uploads/brands/oliver-peoples.png', N'Thương hiệu kính mắt phong cách Hollywood'),
(N'Warby Parker', 'warby-parker', '/uploads/brands/warby-parker.png', N'Thương hiệu kính mắt giá hợp lý của Mỹ'),
(N'Fossil', 'fossil', '/uploads/brands/fossil.png', N'Thương hiệu phụ kiện thời trang phổ biến'),
(N'Calvin Klein', 'calvin-klein', '/uploads/brands/calvin-klein.png', N'Thương hiệu thời trang tối giản của Mỹ'),
(N'Essilor', 'essilor', '/uploads/brands/essilor.png', N'Thương hiệu tròng kính và gọng kính y tế');
GO

INSERT INTO products (category_id, brand_id, name, slug, sku, description, frame_shape, frame_material, gender, price, sale_price, stock_quantity) VALUES
(3, 1, N'Kính râm Ray-Ban Aviator Classic RB3025', 'ray-ban-aviator-classic-rb3025', 'EYE-0001', N'Kính râm phi công kinh điển với tròng kính chống tia UV, gọng kim loại bền bỉ', N'phi công', N'kim loại', 'male', 3200000, 2900000, 45),
(3, 1, N'Kính râm Ray-Ban Wayfarer Classic RB2140', 'ray-ban-wayfarer-classic-rb2140', 'EYE-0002', N'Thiết kế Wayfarer huyền thoại, phù hợp mọi khuôn mặt, tròng kính chống chói', N'vuông', N'nhựa', 'unisex', 2950000, NULL, 60),
(1, 1, N'Gọng kính Ray-Ban Clubmaster RB3016', 'ray-ban-clubmaster-rb3016', 'EYE-0003', N'Gọng kính phong cách cổ điển kết hợp kim loại và nhựa cao cấp', N'browline', N'kết hợp kim loại và nhựa', 'male', 2750000, 2500000, 38),
(4, 1, N'Kính mắt Ray-Ban Round Metal RB3447', 'ray-ban-round-metal-rb3447', 'EYE-0004', N'Gọng tròn phong cách retro, chất liệu kim loại nhẹ', N'tròn', N'kim loại', 'female', 2600000, NULL, 30),
(4, 1, N'Kính mắt Ray-Ban Erika RB4171', 'ray-ban-erika-rb4171', 'EYE-0005', N'Thiết kế trẻ trung năng động dành cho phái nữ', N'oval', N'nhựa', 'female', 2450000, 2200000, 42),
(3, 2, N'Kính râm Oakley Holbrook OO9102', 'oakley-holbrook-oo9102', 'EYE-0006', N'Kính thể thao phong cách đường phố, tròng chống va đập', N'vuông', N'nhựa O Matter', 'male', 3450000, NULL, 35),
(7, 2, N'Kính thể thao Oakley Radar EV Path', 'oakley-radar-ev-path', 'EYE-0007', N'Thiết kế khí động học cho vận động viên chuyên nghiệp', N'thể thao', N'nhựa cao cấp', 'male', 4200000, 3900000, 25),
(7, 2, N'Kính thể thao Oakley Flak 2.0 XL', 'oakley-flak-2-0-xl', 'EYE-0008', N'Tầm nhìn rộng, chống trượt khi vận động mạnh', N'thể thao', N'nhựa O Matter', 'unisex', 3980000, NULL, 28),
(3, 2, N'Kính râm Oakley Frogskins', 'oakley-frogskins', 'EYE-0009', N'Phong cách retro California, nhẹ và bền', N'vuông', N'nhựa', 'unisex', 2890000, 2600000, 40),
(7, 2, N'Kính thể thao Oakley Sutro', 'oakley-sutro', 'EYE-0010', N'Thiết kế dành cho đạp xe và chạy bộ chuyên nghiệp', N'thể thao', N'nhựa cao cấp', 'male', 4350000, NULL, 22),
(4, 3, N'Kính mắt Gucci GG0061S', 'gucci-gg0061s', 'EYE-0011', N'Thiết kế sang trọng mang dấu ấn thời trang cao cấp', N'cat-eye', N'acetate', 'female', 8900000, 8200000, 15),
(2, 3, N'Gọng kính Gucci GG0010O', 'gucci-gg0010o', 'EYE-0012', N'Gọng kính cận nữ tinh tế với họa tiết logo đặc trưng', N'oval', N'acetate', 'female', 7600000, NULL, 18),
(3, 3, N'Kính râm Gucci GG0396S', 'gucci-gg0396s', 'EYE-0013', N'Kính râm phong cách quý phái, tròng chống UV400', N'vuông', N'acetate', 'male', 9200000, 8500000, 12),
(2, 3, N'Gọng kính Gucci GG0271O', 'gucci-gg0271o', 'EYE-0014', N'Thiết kế tối giản nhưng vẫn đậm chất thời trang', N'tròn', N'kim loại', 'female', 7900000, NULL, 16),
(4, 3, N'Kính mắt Gucci GG0110S', 'gucci-gg0110s', 'EYE-0015', N'Kính mắt phối màu nổi bật, chất liệu cao cấp', N'browline', N'acetate', 'unisex', 8700000, 7900000, 14),
(4, 4, N'Kính mắt Prada PR 17WS', 'prada-pr-17ws', 'EYE-0016', N'Thiết kế thanh lịch dành cho phái đẹp yêu thời trang', N'cat-eye', N'acetate', 'female', 7200000, NULL, 20),
(7, 4, N'Kính thể thao Prada Linea Rossa PR 01OS', 'prada-linea-rossa-pr-01os', 'EYE-0017', N'Dòng thể thao cao cấp với chất liệu siêu nhẹ', N'thể thao', N'nylon', 'male', 6800000, 6300000, 22),
(3, 4, N'Kính râm Prada PR 16WS', 'prada-pr-16ws', 'EYE-0018', N'Kính râm phong cách hiện đại, tròng phân cực', N'vuông', N'acetate', 'unisex', 7500000, NULL, 19),
(2, 4, N'Gọng kính Prada PR 08YV', 'prada-pr-08yv', 'EYE-0019', N'Gọng kính nữ tinh giản, phù hợp phong cách công sở', N'oval', N'kim loại', 'female', 6900000, 6400000, 21),
(4, 4, N'Kính mắt Prada PR 63XS', 'prada-pr-63xs', 'EYE-0020', N'Thiết kế độc đáo với chi tiết kim loại tinh xảo', N'geometric', N'kết hợp kim loại và acetate', 'unisex', 7350000, NULL, 17),
(1, 5, N'Gọng kính Tom Ford FT5401', 'tom-ford-ft5401', 'EYE-0021', N'Gọng kính nam sang trọng, phù hợp môi trường công sở', N'chữ nhật', N'acetate', 'male', 6500000, 6000000, 24),
(3, 5, N'Kính râm Tom Ford Snowdon FT0237', 'tom-ford-snowdon-ft0237', 'EYE-0022', N'Phong cách phi công hiện đại pha nét cổ điển', N'phi công', N'acetate', 'male', 7100000, NULL, 20),
(2, 5, N'Gọng kính Tom Ford FT5634-B', 'tom-ford-ft5634-b', 'EYE-0023', N'Thiết kế nữ tính với đường nét mềm mại', N'cat-eye', N'acetate', 'female', 6700000, 6100000, 23),
(4, 5, N'Kính mắt Tom Ford FT0522', 'tom-ford-ft0522', 'EYE-0024', N'Kính mắt unisex phong cách tối giản sang trọng', N'tròn', N'kim loại', 'unisex', 6300000, NULL, 26),
(1, 5, N'Gọng kính Tom Ford FT5749', 'tom-ford-ft5749', 'EYE-0025', N'Gọng kính nam bản rộng, phù hợp khuôn mặt vuông', N'vuông', N'acetate', 'male', 6600000, 6050000, 22),
(1, 6, N'Gọng kính Oliver Peoples Gregory Peck', 'oliver-peoples-gregory-peck', 'EYE-0026', N'Thiết kế huyền thoại lấy cảm hứng từ điện ảnh cổ điển', N'tròn', N'acetate', 'male', 5900000, NULL, 27),
(1, 6, N'Gọng kính Oliver Peoples Cary Grant', 'oliver-peoples-cary-grant', 'EYE-0027', N'Phong cách lịch lãm dành cho quý ông hiện đại', N'browline', N'acetate', 'male', 6100000, 5700000, 25),
(2, 6, N'Gọng kính Oliver Peoples OV5183', 'oliver-peoples-ov5183', 'EYE-0028', N'Thiết kế nữ tính tinh tế, chất liệu acetate cao cấp', N'oval', N'acetate', 'female', 5800000, NULL, 24),
(4, 6, N'Kính mắt Oliver Peoples Sheldrake', 'oliver-peoples-sheldrake', 'EYE-0029', N'Kính mắt phong cách retro được yêu thích tại Hollywood', N'tròn', N'kim loại', 'unisex', 6300000, 5850000, 19),
(1, 6, N'Gọng kính Oliver Peoples OV5316', 'oliver-peoples-ov5316', 'EYE-0030', N'Gọng kính bản nhẹ, phù hợp đeo cả ngày dài', N'chữ nhật', N'acetate', 'male', 5950000, NULL, 21),
(1, 7, N'Gọng kính Warby Parker Percey', 'warby-parker-percey', 'EYE-0031', N'Thiết kế tối giản hiện đại với giá hợp lý', N'vuông', N'acetate', 'male', 2200000, NULL, 50),
(1, 7, N'Gọng kính Warby Parker Durand', 'warby-parker-durand', 'EYE-0032', N'Gọng kính bản dày cá tính cho nam giới', N'chữ nhật', N'acetate', 'male', 2350000, 2100000, 48),
(2, 7, N'Gọng kính Warby Parker Haskell', 'warby-parker-haskell', 'EYE-0033', N'Thiết kế nữ tính nhẹ nhàng phù hợp mọi lứa tuổi', N'tròn', N'acetate', 'female', 2150000, NULL, 52),
(2, 7, N'Gọng kính Warby Parker Louise', 'warby-parker-louise', 'EYE-0034', N'Gọng kính nữ dáng cat-eye thời thượng', N'cat-eye', N'acetate', 'female', 2280000, 2050000, 46),
(9, 7, N'Kính đọc sách Warby Parker Chamberlain', 'warby-parker-chamberlain', 'EYE-0035', N'Kính đọc sách với tròng chống mỏi mắt', N'chữ nhật', N'acetate', 'unisex', 2400000, NULL, 55),
(1, 8, N'Gọng kính Fossil FOS 2062', 'fossil-fos-2062', 'EYE-0036', N'Thiết kế năng động phù hợp phong cách trẻ trung', N'chữ nhật', N'nhựa', 'male', 1850000, 1650000, 60),
(2, 8, N'Gọng kính Fossil FOS 3097', 'fossil-fos-3097', 'EYE-0037', N'Gọng kính nữ nhẹ nhàng, màu sắc đa dạng', N'oval', N'nhựa', 'female', 1780000, NULL, 58),
(3, 8, N'Kính râm Fossil FOS 7039', 'fossil-fos-7039', 'EYE-0038', N'Kính râm giá tốt cho người mới bắt đầu', N'vuông', N'nhựa', 'male', 1650000, 1450000, 62),
(4, 8, N'Kính mắt Fossil FOS 6039', 'fossil-fos-6039', 'EYE-0039', N'Thiết kế unisex phù hợp phong cách năng động', N'tròn', N'nhựa', 'unisex', 1720000, NULL, 57),
(9, 8, N'Kính đọc sách Fossil FOS 2130', 'fossil-fos-2130', 'EYE-0040', N'Kính đọc sách nhẹ, gọng dẻo linh hoạt', N'chữ nhật', N'nhựa dẻo', 'unisex', 1590000, 1400000, 65),
(1, 9, N'Gọng kính Calvin Klein CK20309', 'calvin-klein-ck20309', 'EYE-0041', N'Thiết kế tối giản chuẩn phong cách CK', N'chữ nhật', N'kim loại', 'male', 2600000, NULL, 33),
(2, 9, N'Gọng kính Calvin Klein CK20517', 'calvin-klein-ck20517', 'EYE-0042', N'Gọng kính nữ thanh lịch, phù hợp môi trường công sở', N'oval', N'kim loại', 'female', 2550000, 2300000, 36),
(3, 9, N'Kính râm Calvin Klein CK21501S', 'calvin-klein-ck21501s', 'EYE-0043', N'Kính râm hiện đại với tròng chống UV', N'vuông', N'nhựa', 'unisex', 2700000, NULL, 31),
(9, 9, N'Kính đọc sách Calvin Klein CK20706', 'calvin-klein-ck20706', 'EYE-0044', N'Kính đọc sách phong cách tối giản CK', N'chữ nhật', N'kim loại', 'unisex', 2450000, 2200000, 34),
(6, 9, N'Gọng kính trẻ em Calvin Klein CK19538', 'calvin-klein-ck19538', 'EYE-0045', N'Gọng kính trẻ em bền nhẹ, an toàn cho bé', N'tròn', N'nhựa dẻo', 'unisex', 1350000, NULL, 40),
(8, 10, N'Kính chống ánh sáng xanh Essilor Blue Block', 'essilor-blue-block', 'EYE-0046', N'Tròng kính lọc ánh sáng xanh bảo vệ mắt khi dùng máy tính', N'vuông', N'nhựa TR90', 'unisex', 1450000, 1300000, 70),
(9, 10, N'Kính đọc sách Essilor Comfort Reading', 'essilor-comfort-reading', 'EYE-0047', N'Kính đọc sách với tròng đa tròng thoải mái', N'chữ nhật', N'nhựa TR90', 'unisex', 1200000, NULL, 75),
(6, 10, N'Gọng kính trẻ em Essilor Kids Flex', 'essilor-kids-flex', 'EYE-0048', N'Gọng kính trẻ em dẻo dai, chống gãy khi va đập', N'tròn', N'nhựa dẻo TR90', 'unisex', 990000, 890000, 80),
(7, 10, N'Kính thể thao Essilor Active Sport', 'essilor-active-sport', 'EYE-0049', N'Kính thể thao chống trượt, phù hợp vận động ngoài trời', N'thể thao', N'nhựa TR90', 'unisex', 1650000, NULL, 45),
(5, 10, N'Kính áp tròng Essilor Daily 30 Ngày', 'essilor-daily-contact-30', 'EYE-0050', N'Hộp 30 chiếc kính áp tròng dùng hàng ngày, thoáng khí cao', NULL, N'hydrogel', 'unisex', 450000, 400000, 100);
GO

INSERT INTO users (role_id, full_name, email, phone, password_hash, avatar_url, gender, date_of_birth, is_active, is_verified) VALUES
(1, N'Admin Hệ Thống', 'admin@eyewearshop.vn', '0909000001', 'pbkdf2:sha256:600000$a1b2c3d4e5$f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c3d4e5f6a7', NULL, 'male', '1990-01-15', 1, 1),
(1, N'Nguyễn Quản Trị', 'quantri@eyewearshop.vn', '0909000002', 'pbkdf2:sha256:600000$b2c3d4e5f6$a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c3d4e5f6a7b8', NULL, 'female', '1992-03-22', 1, 1),
(1, N'Trần Thị Vận Hành', 'vanhanh@eyewearshop.vn', '0909000003', 'pbkdf2:sha256:600000$c3d4e5f6a7$b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c3d4e5f6a7b8c9', NULL, 'female', '1994-07-08', 1, 1),
(3, N'Nguyễn Văn An', 'nguyenvanan@gmail.com', '0901234501', 'pbkdf2:sha256:600000$d001$hash0001hash0001hash0001hash0001hash0001hash0001hash0001hash0001', NULL, 'male', '1995-05-10', 1, 1),
(3, N'Trần Thị Bích', 'tranthibich@gmail.com', '0901234502', 'pbkdf2:sha256:600000$d002$hash0002hash0002hash0002hash0002hash0002hash0002hash0002hash0002', NULL, 'female', '1996-08-21', 1, 1),
(3, N'Lê Hoàng Nam', 'lehoangnam@gmail.com', '0901234503', 'pbkdf2:sha256:600000$d003$hash0003hash0003hash0003hash0003hash0003hash0003hash0003hash0003', NULL, 'male', '1993-02-14', 1, 1),
(3, N'Phạm Thị Hương', 'phamthihuong@gmail.com', '0901234504', 'pbkdf2:sha256:600000$d004$hash0004hash0004hash0004hash0004hash0004hash0004hash0004hash0004', NULL, 'female', '1998-11-30', 1, 1),
(3, N'Hoàng Văn Đức', 'hoangvanduc@gmail.com', '0901234505', 'pbkdf2:sha256:600000$d005$hash0005hash0005hash0005hash0005hash0005hash0005hash0005hash0005', NULL, 'male', '1990-06-18', 1, 1),
(3, N'Vũ Thị Lan', 'vuthilan@gmail.com', '0901234506', 'pbkdf2:sha256:600000$d006$hash0006hash0006hash0006hash0006hash0006hash0006hash0006hash0006', NULL, 'female', '1997-09-25', 1, 1),
(3, N'Đặng Minh Tuấn', 'dangminhtuan@gmail.com', '0901234507', 'pbkdf2:sha256:600000$d007$hash0007hash0007hash0007hash0007hash0007hash0007hash0007hash0007', NULL, 'male', '1994-12-03', 1, 1),
(3, N'Bùi Thị Ngọc', 'buithingoc@gmail.com', '0901234508', 'pbkdf2:sha256:600000$d008$hash0008hash0008hash0008hash0008hash0008hash0008hash0008hash0008', NULL, 'female', '1999-04-07', 1, 1),
(3, N'Đỗ Văn Long', 'dovanlong@gmail.com', '0901234509', 'pbkdf2:sha256:600000$d009$hash0009hash0009hash0009hash0009hash0009hash0009hash0009hash0009', NULL, 'male', '1991-10-19', 1, 1),
(3, N'Ngô Thị Mai', 'ngothimai@gmail.com', '0901234510', 'pbkdf2:sha256:600000$d010$hash0010hash0010hash0010hash0010hash0010hash0010hash0010hash0010', NULL, 'female', '1996-01-27', 1, 1),
(3, N'Dương Văn Hùng', 'duongvanhung@gmail.com', '0901234511', 'pbkdf2:sha256:600000$d011$hash0011hash0011hash0011hash0011hash0011hash0011hash0011hash0011', NULL, 'male', '1993-07-12', 1, 1),
(3, N'Lý Thị Thu', 'lythithu@gmail.com', '0901234512', 'pbkdf2:sha256:600000$d012$hash0012hash0012hash0012hash0012hash0012hash0012hash0012hash0012', NULL, 'female', '1995-03-05', 1, 1),
(3, N'Phan Văn Sơn', 'phanvanson@gmail.com', '0901234513', 'pbkdf2:sha256:600000$d013$hash0013hash0013hash0013hash0013hash0013hash0013hash0013hash0013', NULL, 'male', '1992-05-29', 1, 1),
(3, N'Đinh Thị Hoa', 'dinhthihoa@gmail.com', '0901234514', 'pbkdf2:sha256:600000$d014$hash0014hash0014hash0014hash0014hash0014hash0014hash0014hash0014', NULL, 'female', '1998-08-16', 1, 1),
(3, N'Trịnh Văn Khoa', 'trinhvankhoa@gmail.com', '0901234515', 'pbkdf2:sha256:600000$d015$hash0015hash0015hash0015hash0015hash0015hash0015hash0015hash0015', NULL, 'male', '1990-11-22', 1, 1),
(3, N'Tô Thị Yến', 'tothiyen@gmail.com', '0901234516', 'pbkdf2:sha256:600000$d016$hash0016hash0016hash0016hash0016hash0016hash0016hash0016hash0016', NULL, 'female', '1997-02-09', 1, 1),
(3, N'Lâm Văn Phúc', 'lamvanphuc@gmail.com', '0901234517', 'pbkdf2:sha256:600000$d017$hash0017hash0017hash0017hash0017hash0017hash0017hash0017hash0017', NULL, 'male', '1994-09-14', 1, 1),
(3, N'Chu Thị Trang', 'chuthitrang@gmail.com', '0901234518', 'pbkdf2:sha256:600000$d018$hash0018hash0018hash0018hash0018hash0018hash0018hash0018hash0018', NULL, 'female', '1999-06-03', 1, 1),
(3, N'Vương Văn Quang', 'vuongvanquang@gmail.com', '0901234519', 'pbkdf2:sha256:600000$d019$hash0019hash0019hash0019hash0019hash0019hash0019hash0019hash0019', NULL, 'male', '1991-01-08', 1, 1),
(3, N'Hồ Thị Diễm', 'hothidiem@gmail.com', '0901234520', 'pbkdf2:sha256:600000$d020$hash0020hash0020hash0020hash0020hash0020hash0020hash0020hash0020', NULL, 'female', '1996-04-17', 1, 1),
(3, N'Mai Văn Tài', 'maivantai@gmail.com', '0901234521', 'pbkdf2:sha256:600000$d021$hash0021hash0021hash0021hash0021hash0021hash0021hash0021hash0021', NULL, 'male', '1993-10-25', 1, 1),
(3, N'Đào Thị Thanh', 'daothithanh@gmail.com', '0901234522', 'pbkdf2:sha256:600000$d022$hash0022hash0022hash0022hash0022hash0022hash0022hash0022hash0022', NULL, 'female', '1995-12-11', 1, 1),
(3, N'Kiều Văn Hải', 'kieuvanhai@gmail.com', '0901234523', 'pbkdf2:sha256:600000$d023$hash0023hash0023hash0023hash0023hash0023hash0023hash0023hash0023', NULL, 'male', '1992-07-30', 1, 1),
(3, N'Đường Thị Loan', 'duongthiloan@gmail.com', '0901234524', 'pbkdf2:sha256:600000$d024$hash0024hash0024hash0024hash0024hash0024hash0024hash0024hash0024', NULL, 'female', '1998-03-19', 1, 1),
(3, N'Tạ Văn Bình', 'tavanbinh@gmail.com', '0901234525', 'pbkdf2:sha256:600000$d025$hash0025hash0025hash0025hash0025hash0025hash0025hash0025hash0025', NULL, 'male', '1990-08-06', 1, 1),
(3, N'Thái Thị Nga', 'thaithinga@gmail.com', '0901234526', 'pbkdf2:sha256:600000$d026$hash0026hash0026hash0026hash0026hash0026hash0026hash0026hash0026', NULL, 'female', '1997-05-23', 1, 1),
(3, N'Nguyễn Thị Kim Anh', 'nguyenthikimanh@gmail.com', '0901234527', 'pbkdf2:sha256:600000$d027$hash0027hash0027hash0027hash0027hash0027hash0027hash0027hash0027', NULL, 'female', '1994-02-28', 1, 1),
(3, N'Trần Văn Phong', 'tranvanphong@gmail.com', '0901234528', 'pbkdf2:sha256:600000$d028$hash0028hash0028hash0028hash0028hash0028hash0028hash0028hash0028', NULL, 'male', '1999-09-15', 1, 1),
(3, N'Lê Thị Xuân', 'lethixuan@gmail.com', '0901234529', 'pbkdf2:sha256:600000$d029$hash0029hash0029hash0029hash0029hash0029hash0029hash0029hash0029', NULL, 'female', '1991-06-02', 1, 1),
(3, N'Phạm Văn Đạt', 'phamvandat@gmail.com', '0901234530', 'pbkdf2:sha256:600000$d030$hash0030hash0030hash0030hash0030hash0030hash0030hash0030hash0030', NULL, 'male', '1996-11-09', 1, 1);
GO

INSERT INTO shipping_addresses (user_id, recipient_name, recipient_phone, province, district, ward, detail_address, is_default) VALUES
(4, N'Nguyễn Văn An', '0901234501', N'Hà Nội', N'Quận Cầu Giấy', N'Phường Dịch Vọng', N'Số 12 Ngõ 34 Đường Xuân Thủy', 1),
(5, N'Trần Thị Bích', '0901234502', N'TP. Hồ Chí Minh', N'Quận 1', N'Phường Bến Nghé', N'Số 45 Đường Nguyễn Huệ', 1),
(6, N'Lê Hoàng Nam', '0901234503', N'Đà Nẵng', N'Quận Hải Châu', N'Phường Thạch Thang', N'Số 78 Đường Bạch Đằng', 1),
(7, N'Phạm Thị Hương', '0901234504', N'Hải Phòng', N'Quận Hồng Bàng', N'Phường Minh Khai', N'Số 23 Đường Điện Biên Phủ', 1),
(8, N'Hoàng Văn Đức', '0901234505', N'Cần Thơ', N'Quận Ninh Kiều', N'Phường An Hòa', N'Số 56 Đường Trần Hưng Đạo', 1),
(9, N'Vũ Thị Lan', '0901234506', N'Nghệ An', N'Thành phố Vinh', N'Phường Trường Thi', N'Số 89 Đường Lê Lợi', 1),
(10, N'Đặng Minh Tuấn', '0901234507', N'Khánh Hòa', N'Thành phố Nha Trang', N'Phường Vĩnh Hải', N'Số 15 Đường Trần Phú', 1),
(11, N'Bùi Thị Ngọc', '0901234508', N'Bình Dương', N'Thành phố Thủ Dầu Một', N'Phường Phú Cường', N'Số 67 Đường Cách Mạng Tháng 8', 1),
(12, N'Đỗ Văn Long', '0901234509', N'Đồng Nai', N'Thành phố Biên Hòa', N'Phường Tân Phong', N'Số 34 Đường Võ Thị Sáu', 1),
(13, N'Ngô Thị Mai', '0901234510', N'Thừa Thiên Huế', N'Thành phố Huế', N'Phường Vĩnh Ninh', N'Số 90 Đường Lê Duẩn', 1),
(14, N'Dương Văn Hùng', '0901234511', N'Hà Nội', N'Quận Đống Đa', N'Phường Láng Hạ', N'Số 21 Đường Láng', 1),
(15, N'Lý Thị Thu', '0901234512', N'TP. Hồ Chí Minh', N'Quận 3', N'Phường Võ Thị Sáu', N'Số 88 Đường Nam Kỳ Khởi Nghĩa', 1),
(16, N'Phan Văn Sơn', '0901234513', N'Đà Nẵng', N'Quận Thanh Khê', N'Phường Tân Chính', N'Số 43 Đường Nguyễn Tất Thành', 1),
(17, N'Đinh Thị Hoa', '0901234514', N'Hải Phòng', N'Quận Hồng Bàng', N'Phường Minh Khai', N'Số 11 Đường Trần Nguyên Hãn', 1),
(18, N'Trịnh Văn Khoa', '0901234515', N'Cần Thơ', N'Quận Ninh Kiều', N'Phường An Hòa', N'Số 29 Đường 3 Tháng 2', 1),
(19, N'Tô Thị Yến', '0901234516', N'Nghệ An', N'Thành phố Vinh', N'Phường Trường Thi', N'Số 52 Đường Nguyễn Văn Cừ', 1),
(20, N'Lâm Văn Phúc', '0901234517', N'Khánh Hòa', N'Thành phố Nha Trang', N'Phường Vĩnh Hải', N'Số 76 Đường Lê Thánh Tôn', 1),
(21, N'Chu Thị Trang', '0901234518', N'Bình Dương', N'Thành phố Thủ Dầu Một', N'Phường Phú Cường', N'Số 39 Đường Yersin', 1),
(22, N'Vương Văn Quang', '0901234519', N'Đồng Nai', N'Thành phố Biên Hòa', N'Phường Tân Phong', N'Số 64 Đường Phạm Văn Thuận', 1),
(23, N'Hồ Thị Diễm', '0901234520', N'Thừa Thiên Huế', N'Thành phố Huế', N'Phường Vĩnh Ninh', N'Số 18 Đường Hùng Vương', 1),
(24, N'Mai Văn Tài', '0901234521', N'Hà Nội', N'Quận Hai Bà Trưng', N'Phường Bạch Mai', N'Số 27 Đường Minh Khai', 1),
(25, N'Đào Thị Thanh', '0901234522', N'TP. Hồ Chí Minh', N'Quận Bình Thạnh', N'Phường 25', N'Số 95 Đường Xô Viết Nghệ Tĩnh', 1),
(26, N'Kiều Văn Hải', '0901234523', N'Đà Nẵng', N'Quận Hải Châu', N'Phường Thạch Thang', N'Số 14 Đường Lê Duẩn', 1),
(27, N'Đường Thị Loan', '0901234524', N'Hải Phòng', N'Quận Hồng Bàng', N'Phường Minh Khai', N'Số 82 Đường Tô Hiệu', 1),
(28, N'Tạ Văn Bình', '0901234525', N'Cần Thơ', N'Quận Ninh Kiều', N'Phường An Hòa', N'Số 37 Đường Mậu Thân', 1),
(29, N'Thái Thị Nga', '0901234526', N'Nghệ An', N'Thành phố Vinh', N'Phường Trường Thi', N'Số 60 Đường Quang Trung', 1),
(30, N'Nguyễn Thị Kim Anh', '0901234527', N'Khánh Hòa', N'Thành phố Nha Trang', N'Phường Vĩnh Hải', N'Số 71 Đường Hùng Vương', 1),
(31, N'Trần Văn Phong', '0901234528', N'Bình Dương', N'Thành phố Thủ Dầu Một', N'Phường Phú Cường', N'Số 48 Đường Đại Lộ Bình Dương', 1),
(32, N'Lê Thị Xuân', '0901234529', N'Đồng Nai', N'Thành phố Biên Hòa', N'Phường Tân Phong', N'Số 25 Đường Đồng Khởi', 1),
(33, N'Phạm Văn Đạt', '0901234530', N'Thừa Thiên Huế', N'Thành phố Huế', N'Phường Vĩnh Ninh', N'Số 53 Đường Bà Triệu', 1);
GO

INSERT INTO banners (title, image_url, link_url, position, sort_order, is_active, start_date, end_date) VALUES
(N'Ưu đãi hè rực rỡ - Giảm đến 30%', '/uploads/banners/summer-sale.jpg', '/products?promotion=summer', 'home_slider', 1, 1, '2026-06-01', '2026-08-31'),
(N'Bộ sưu tập kính râm mới 2026', '/uploads/banners/new-collection-2026.jpg', '/categories/kinh-ram-nam', 'home_slider', 2, 1, '2026-01-01', '2026-12-31'),
(N'Kính áp tròng chính hãng - Giao tận nơi', '/uploads/banners/contact-lens.jpg', '/categories/kinh-ap-trong', 'home_middle', 1, 1, '2026-01-01', '2026-12-31'),
(N'Miễn phí kiểm tra thị lực tại cửa hàng', '/uploads/banners/eye-test.jpg', '/pages/eye-test', 'sidebar', 1, 1, '2026-01-01', '2026-12-31'),
(N'Ray-Ban chính hãng giảm giá cuối năm', '/uploads/banners/rayban-year-end.jpg', '/brands/ray-ban', 'home_slider', 3, 1, '2026-11-01', '2026-12-31');
GO

INSERT INTO news (author_id, title, slug, thumbnail_url, summary, content, is_published, published_at) VALUES
(1, N'Cách chọn gọng kính phù hợp với khuôn mặt', 'chon-gong-kinh-phu-hop-khuon-mat', '/uploads/news/face-shape-guide.jpg', N'Hướng dẫn chọn gọng kính dựa trên hình dáng khuôn mặt để tôn lên vẻ ngoài của bạn', N'Việc lựa chọn gọng kính phù hợp với khuôn mặt là yếu tố quan trọng giúp tôn lên nét đẹp tổng thể. Người có khuôn mặt tròn nên chọn gọng vuông hoặc chữ nhật để tạo cảm giác góc cạnh hơn. Ngược lại, người có khuôn mặt vuông nên ưu tiên gọng tròn hoặc oval để cân bằng đường nét. Bài viết cũng chia sẻ thêm về cách chọn màu gọng phù hợp với tông da và phong cách cá nhân.', 1, '2026-02-10'),
(1, N'5 xu hướng kính mắt thịnh hành năm 2026', 'xu-huong-kinh-mat-2026', '/uploads/news/trend-2026.jpg', N'Tổng hợp những xu hướng kính mắt được yêu thích nhất trong năm nay', N'Năm 2026 chứng kiến sự trở lại của gọng kính oversized cùng với các thiết kế tối giản mang phong cách Scandinavian. Bên cạnh đó, kính râm màu pastel và gọng trong suốt cũng đang trở thành lựa chọn được nhiều bạn trẻ yêu thích. Bài viết phân tích chi tiết từng xu hướng kèm gợi ý phối đồ phù hợp.', 1, '2026-03-05'),
(2, N'Kính áp tròng và những điều cần biết trước khi sử dụng', 'kinh-ap-trong-can-biet', '/uploads/news/contact-lens-guide.jpg', N'Những lưu ý quan trọng giúp bạn sử dụng kính áp tròng an toàn và hiệu quả', N'Trước khi sử dụng kính áp tròng, người dùng cần được đo độ chính xác và tư vấn loại kính phù hợp với tình trạng mắt. Việc vệ sinh tay sạch sẽ trước khi đeo, không sử dụng kính quá thời hạn khuyến nghị và bảo quản đúng cách là những yếu tố then chốt giúp bảo vệ sức khỏe đôi mắt lâu dài.', 1, '2026-03-20'),
(2, N'Cách vệ sinh và bảo quản kính mắt đúng cách', 've-sinh-bao-quan-kinh-mat', '/uploads/news/cleaning-guide.jpg', N'Hướng dẫn chi tiết cách làm sạch và bảo quản kính mắt để tăng tuổi thọ sản phẩm', N'Để kính mắt luôn bền đẹp, người dùng nên sử dụng khăn lau chuyên dụng và dung dịch vệ sinh chuyên biệt thay vì nước lau kính thông thường. Nên cất kính trong hộp cứng khi không sử dụng và tránh để kính ở nơi có nhiệt độ cao. Bài viết cũng hướng dẫn cách xử lý khi tròng kính bị trầy nhẹ.', 1, '2026-04-02'),
(3, N'Kính chống ánh sáng xanh có thực sự cần thiết', 'kinh-chong-anh-sang-xanh-co-can-thiet', '/uploads/news/blue-light-glasses.jpg', N'Phân tích tác dụng thực sự của kính chống ánh sáng xanh đối với người làm việc văn phòng', N'Với việc sử dụng máy tính và điện thoại nhiều giờ mỗi ngày, kính chống ánh sáng xanh đang được nhiều người quan tâm. Các nghiên cứu cho thấy loại kính này có thể giúp giảm mỏi mắt và cải thiện chất lượng giấc ngủ khi sử dụng thiết bị điện tử vào buổi tối. Tuy nhiên hiệu quả còn phụ thuộc vào cường độ ánh sáng và thời gian sử dụng thiết bị của từng người.', 1, '2026-04-18'),
(3, N'Phân biệt kính râm chính hãng và hàng giả', 'phan-biet-kinh-ram-chinh-hang-hang-gia', '/uploads/news/authentic-vs-fake.jpg', N'Mẹo nhận biết kính râm chính hãng giúp khách hàng tránh mua phải hàng nhái kém chất lượng', N'Kính râm chính hãng thường có tem chống giả, số serial rõ ràng và đi kèm giấy tờ bảo hành từ nhà phân phối. Chất liệu gọng kính chính hãng thường có độ hoàn thiện cao, không có mùi nhựa nồng và tròng kính có khả năng chống tia UV được kiểm định rõ ràng. Bài viết cung cấp danh sách các dấu hiệu cụ thể để khách hàng tự kiểm tra trước khi mua.', 1, '2026-05-01'),
(1, N'Hướng dẫn đo độ cận thị tại nhà chính xác', 'huong-dan-do-do-can-thi-tai-nha', '/uploads/news/vision-test-guide.jpg', N'Các bước cơ bản giúp bạn tự kiểm tra thị lực tại nhà trước khi đến cửa hàng', N'Việc tự đo độ cận thị tại nhà chỉ mang tính chất tham khảo ban đầu và không thể thay thế cho việc khám mắt chuyên khoa. Bài viết hướng dẫn cách sử dụng bảng đo thị lực tiêu chuẩn và lưu ý về khoảng cách, ánh sáng khi thực hiện kiểm tra để có kết quả tương đối chính xác nhất.', 1, '2026-05-15'),
(2, N'Top 10 thương hiệu kính mắt cao cấp được ưa chuộng', 'top-10-thuong-hieu-kinh-mat-cao-cap', '/uploads/news/top-brands.jpg', N'Danh sách các thương hiệu kính mắt nổi tiếng được khách hàng Việt Nam tin dùng', N'Trong số các thương hiệu kính mắt cao cấp, Ray-Ban và Oakley luôn giữ vị trí dẫn đầu về độ phổ biến nhờ thiết kế đa dạng và giá cả hợp lý. Trong khi đó, các thương hiệu như Gucci, Prada, Tom Ford lại được ưa chuộng bởi nhóm khách hàng yêu thích thời trang cao cấp. Bài viết phân tích đặc điểm nổi bật của từng thương hiệu để khách hàng dễ dàng lựa chọn.', 1, '2026-06-01'),
(3, N'Kính mắt trẻ em - Lưu ý khi lựa chọn cho bé', 'kinh-mat-tre-em-luu-y-lua-chon', '/uploads/news/kids-glasses.jpg', N'Những tiêu chí quan trọng khi chọn mua kính mắt cho trẻ nhỏ', N'Khi chọn kính mắt cho trẻ em, phụ huynh nên ưu tiên gọng kính làm từ chất liệu dẻo, nhẹ và không có cạnh sắc để đảm bảo an toàn. Ngoài ra, tròng kính cần đạt tiêu chuẩn chống trầy xước và chống tia UV để bảo vệ mắt bé trong quá trình phát triển. Bài viết cũng gợi ý một số mẫu gọng kính trẻ em đang được ưa chuộng hiện nay.', 1, '2026-06-20'),
(1, N'Chính sách bảo hành và đổi trả tại Eyewear Shop', 'chinh-sach-bao-hanh-doi-tra', '/uploads/news/warranty-policy.jpg', N'Thông tin chi tiết về chính sách bảo hành, đổi trả sản phẩm dành cho khách hàng', N'Eyewear Shop áp dụng chính sách đổi trả trong vòng 7 ngày kể từ khi nhận hàng đối với sản phẩm còn nguyên tem, chưa qua sử dụng. Đối với lỗi từ nhà sản xuất, khách hàng được bảo hành miễn phí trong thời gian quy định của từng thương hiệu. Bài viết hướng dẫn chi tiết quy trình gửi yêu cầu đổi trả và bảo hành trực tuyến.', 1, '2026-07-01');
GO

DECLARE @i INT = 1;
DECLARE @customer_id INT;
DECLARE @product_id INT;
DECLARE @address_id INT;
DECLARE @order_id INT;
DECLARE @quantity INT;
DECLARE @unit_price DECIMAL(12,2);
DECLARE @subtotal DECIMAL(12,2);
DECLARE @shipping_fee DECIMAL(12,2);
DECLARE @discount DECIMAL(12,2);
DECLARE @total DECIMAL(12,2);
DECLARE @order_status VARCHAR(20);
DECLARE @payment_method VARCHAR(20);
DECLARE @order_code VARCHAR(30);
DECLARE @product_name NVARCHAR(150);
DECLARE @recipient_name NVARCHAR(100);
DECLARE @recipient_phone VARCHAR(20);
DECLARE @full_address NVARCHAR(500);
DECLARE @days_offset INT;
DECLARE @status_index INT;
DECLARE @payment_index INT;

WHILE @i <= 100
BEGIN
    SET @customer_id = 4 + ABS(CHECKSUM(NEWID())) % 30;
    SET @product_id = 1 + ABS(CHECKSUM(NEWID())) % 50;
    SET @quantity = 1 + ABS(CHECKSUM(NEWID())) % 3;
    SET @days_offset = ABS(CHECKSUM(NEWID())) % 180;
    SET @status_index = ABS(CHECKSUM(NEWID())) % 5;
    SET @payment_index = ABS(CHECKSUM(NEWID())) % 2;

    SELECT @address_id = id, @recipient_name = recipient_name, @recipient_phone = recipient_phone,
           @full_address = detail_address + N', ' + ward + N', ' + district + N', ' + province
    FROM shipping_addresses
    WHERE user_id = @customer_id;

    SELECT @unit_price = price, @product_name = name FROM products WHERE id = @product_id;

    SET @subtotal = @unit_price * @quantity;
    SET @shipping_fee = 30000;
    SET @discount = CASE WHEN @subtotal > 5000000 THEN 200000 ELSE 0 END;
    SET @total = @subtotal + @shipping_fee - @discount;

    SET @order_status = CASE @status_index
        WHEN 0 THEN 'pending'
        WHEN 1 THEN 'confirmed'
        WHEN 2 THEN 'shipping'
        WHEN 3 THEN 'completed'
        ELSE 'cancelled'
    END;

    SET @payment_method = CASE @payment_index WHEN 0 THEN 'cod' ELSE 'bank_transfer' END;
    SET @order_code = 'ORD' + RIGHT('000000' + CAST(@i AS VARCHAR(6)), 6);

    INSERT INTO orders (order_code, user_id, shipping_address_id, recipient_name, recipient_phone, full_address_snapshot, payment_method, status, subtotal_amount, discount_amount, shipping_fee, total_amount, note, created_at, updated_at)
    VALUES (@order_code, @customer_id, @address_id, @recipient_name, @recipient_phone, @full_address, @payment_method, @order_status, @subtotal, @discount, @shipping_fee, @total, NULL, DATEADD(DAY, -@days_offset, GETDATE()), DATEADD(DAY, -@days_offset, GETDATE()));

    SET @order_id = SCOPE_IDENTITY();

    INSERT INTO order_items (order_id, product_id, product_name_snapshot, unit_price, quantity, line_total, created_at)
    VALUES (@order_id, @product_id, @product_name, @unit_price, @quantity, @subtotal, DATEADD(DAY, -@days_offset, GETDATE()));

    SET @i = @i + 1;
END
GO

DECLARE @j INT = 1;
DECLARE @rev_product_id INT;
DECLARE @rev_user_id INT;
DECLARE @rating TINYINT;
DECLARE @comment_index INT;
DECLARE @comment_text NVARCHAR(MAX);
DECLARE @rev_days_offset INT;

WHILE @j <= 100
BEGIN
    SET @rev_product_id = 1 + ABS(CHECKSUM(NEWID())) % 50;
    SET @rev_user_id = 4 + ABS(CHECKSUM(NEWID())) % 30;
    SET @rating = 1 + ABS(CHECKSUM(NEWID())) % 5;
    SET @comment_index = ABS(CHECKSUM(NEWID())) % 10;
    SET @rev_days_offset = ABS(CHECKSUM(NEWID())) % 150;

    SET @comment_text = CASE @comment_index
        WHEN 0 THEN N'Sản phẩm chất lượng tốt, đóng gói cẩn thận, giao hàng nhanh'
        WHEN 1 THEN N'Gọng kính đẹp, đeo rất vừa vặn và thoải mái'
        WHEN 2 THEN N'Chất liệu cao cấp, đúng như mô tả trên website'
        WHEN 3 THEN N'Giá cả hợp lý so với chất lượng sản phẩm mang lại'
        WHEN 4 THEN N'Màu sắc thực tế giống hình ảnh, rất hài lòng'
        WHEN 5 THEN N'Dịch vụ chăm sóc khách hàng nhiệt tình, tư vấn kỹ'
        WHEN 6 THEN N'Kính hơi rộng so với khuôn mặt nhưng vẫn đeo được'
        WHEN 7 THEN N'Sẽ ủng hộ shop trong những lần mua sắm tiếp theo'
        WHEN 8 THEN N'Thời gian giao hàng hơi lâu nhưng chất lượng ổn'
        ELSE N'Rất đáng tiền, phù hợp cho cả đi làm và đi chơi'
    END;

    DECLARE @order_item_id INT;

    SELECT TOP 1
        @order_item_id = oi.id
    FROM order_items oi
    LEFT JOIN reviews r
        ON oi.id = r.order_item_id
    WHERE r.order_item_id IS NULL
    ORDER BY NEWID();

    INSERT INTO reviews (product_id, user_id, order_item_id, rating, comment, is_visible, created_at, updated_at)
    VALUES (@rev_product_id, @rev_user_id, @order_item_id, @rating, @comment_text, 1, DATEADD(DAY, -@rev_days_offset, GETDATE()), DATEADD(DAY, -@rev_days_offset, GETDATE()));

    SET @j = @j + 1;
END
GO