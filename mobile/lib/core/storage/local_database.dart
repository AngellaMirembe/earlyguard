import 'dart:convert';
import 'package:path/path.dart' as p;
import 'package:sqflite/sqflite.dart';

/// Offline-first SQLite store for cached hazard data, evacuation shelters,
/// emergency contacts, and queued outbound mutations (reports, SOS, alert acks).
class LocalOfflineDatabase {
  Database? _db;

  Future<Database> get database async {
    if (_db != null) return _db!;
    final dbPath = await getDatabasesPath();
    final fullPath = p.join(dbPath, 'earlyguard_offline.db');
    _db = await openDatabase(
      fullPath,
      version: 1,
      onCreate: (db, version) async {
        await db.execute('''
          CREATE TABLE kv_cache (
            cache_key TEXT PRIMARY KEY,
            payload_json TEXT NOT NULL,
            updated_at TEXT NOT NULL
          )
        ''');
        await db.execute('''
          CREATE TABLE sync_queue (
            client_mutation_id TEXT PRIMARY KEY,
            mutation_type TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            retry_count INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
          )
        ''');
      },
    );
    return _db!;
  }

  Future<void> putCache(String key, Map<String, dynamic> data) async {
    final db = await database;
    await db.insert(
      'kv_cache',
      {
        'cache_key': key,
        'payload_json': jsonEncode(data),
        'updated_at': DateTime.now().toUtc().toIso8601String(),
      },
      conflictAlgorithm: ConflictAlgorithm.replace,
    );
  }

  Future<Map<String, dynamic>?> getCache(String key) async {
    final db = await database;
    final rows = await db.query('kv_cache', where: 'cache_key = ?', whereArgs: [key]);
    if (rows.isEmpty) return null;
    return {
      'data': jsonDecode(rows.first['payload_json'] as String),
      'updated_at': rows.first['updated_at'],
    };
  }

  Future<void> enqueueMutation({
    required String clientMutationId,
    required String mutationType,
    required Map<String, dynamic> payload,
  }) async {
    final db = await database;
    await db.insert(
      'sync_queue',
      {
        'client_mutation_id': clientMutationId,
        'mutation_type': mutationType,
        'payload_json': jsonEncode(payload),
        'status': 'pending',
        'retry_count': 0,
        'created_at': DateTime.now().toUtc().toIso8601String(),
      },
      conflictAlgorithm: ConflictAlgorithm.replace,
    );
  }

  Future<List<Map<String, dynamic>>> pendingMutations() async {
    final db = await database;
    final rows = await db.query(
      'sync_queue',
      where: 'status = ?',
      whereArgs: ['pending'],
      orderBy: 'created_at ASC',
    );
    return rows
        .map((r) => {
              'client_mutation_id': r['client_mutation_id'],
              'mutation_type': r['mutation_type'],
              'payload': jsonDecode(r['payload_json'] as String),
              'created_at': r['created_at'],
            })
        .toList();
  }

  Future<void> markSynced(String clientMutationId) async {
    final db = await database;
    await db.delete('sync_queue', where: 'client_mutation_id = ?', whereArgs: [clientMutationId]);
  }

  Future<int> pendingCount() async {
    final db = await database;
    final result = await db.rawQuery("SELECT COUNT(*) as cnt FROM sync_queue WHERE status = 'pending'");
    return Sqflite.firstIntValue(result) ?? 0;
  }
}
