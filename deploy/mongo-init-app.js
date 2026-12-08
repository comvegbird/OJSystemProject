const appDatabase = db.getSiblingDB(process.env.MONGO_INITDB_DATABASE);

appDatabase.createUser({
  user: process.env.OJ_MONGO_APP_USER,
  pwd: process.env.OJ_MONGO_APP_PASSWORD,
  roles: [{role: 'readWrite', db: appDatabase.getName()}]
});
