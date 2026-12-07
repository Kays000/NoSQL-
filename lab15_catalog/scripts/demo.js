// Демонстрация в mongosh (mongosh "$MONGO_URI" scripts/demo.js)
use("lab15_catalog");
db.products.createIndex({sku: 1}, {unique: true, name: "uniq_sku"});
db.products.insertOne({sku: "DEMO-1", name: "Demo phone", category: "phones", price: 499, stock: 3});
try { db.products.insertOne({sku: "DEMO-1", name: "dup", category: "phones", price: 1, stock: 1}); }
catch (e) { print("Ожидаемая ошибка:", e.code); }   // 11000
printjson(db.products.find({category: "phones", price: {$gte: 100, $lte: 600}}).sort({price: 1}).limit(5).toArray());
db.products.updateOne({sku: "DEMO-1"}, {$set: {price: 449}});
printjson(db.products.findOne({sku: "DEMO-1"}));
db.products.deleteOne({sku: "DEMO-1"});          // удаляем только тестовую запись
print("Осталось DEMO-1:", db.products.countDocuments({sku: "DEMO-1"}));
db.products.find({category: "phones", price: {$gte: 100, $lte: 600}}).sort({price: 1}).limit(20).explain("executionStats");
