// Запуск (подставьте свои пароли, не коммитьте их):
//   mongosh "mongodb://root:<ROOT_PASSWORD>@localhost:27017/admin" scripts/setup_roles.js
// Создаёт двух пользователей на учебной БД lab15_catalog.
const appDb = db.getSiblingDB("lab15_catalog");
appDb.createUser({
  user: "catalog_app", pwd: passwordPrompt(),
  roles: [{ role: "readWrite", db: "lab15_catalog" }]
});
appDb.createUser({
  user: "catalog_ro", pwd: passwordPrompt(),
  roles: [{ role: "read", db: "lab15_catalog" }]
});
// Тесты используют БД lab15_catalog_test — выдайте readWrite и на неё:
appDb.updateUser("catalog_app", {
  roles: [{ role: "readWrite", db: "lab15_catalog" },
          { role: "readWrite", db: "lab15_catalog_test" }]
});
print("Пользователи созданы");
