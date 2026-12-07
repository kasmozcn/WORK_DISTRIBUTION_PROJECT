import 'dart:convert';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:uuid/uuid.dart';

class CardDraft {
  const CardDraft({
    required this.clientRequestId,
    required this.baslik,
    required this.notMetni,
    this.sorumluId,
    this.sonTarihIso,
  });

  final String clientRequestId;
  final String baslik;
  final String notMetni;
  final String? sorumluId;
  final String? sonTarihIso;

  Map<String, dynamic> toJson() => {
        'client_request_id': clientRequestId,
        'baslik': baslik,
        'not_metni': notMetni,
        'sorumlu_id': sorumluId,
        'son_tarih_iso': sonTarihIso,
      };

  factory CardDraft.fromJson(Map<String, dynamic> j) => CardDraft(
        clientRequestId: (j['client_request_id'] as String?) ?? const Uuid().v4(),
        baslik: (j['baslik'] as String?) ?? '',
        notMetni: (j['not_metni'] as String?) ?? '',
        sorumluId: j['sorumlu_id'] as String?,
        sonTarihIso: j['son_tarih_iso'] as String?,
      );
}

class DraftStore {
  static final Map<String, CardDraft> _memory = {};
  static const _prefix = 'gorevakis_draft_';

  static String newRequestId() => const Uuid().v4();

  static Future<void> save(String projectId, CardDraft draft) async {
    _memory[projectId] = draft;
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString('$_prefix$projectId', jsonEncode(draft.toJson()));
    } catch (_) {}
  }

  static Future<CardDraft?> load(String projectId) async {
    if (_memory.containsKey(projectId)) return _memory[projectId];
    try {
      final prefs = await SharedPreferences.getInstance();
      final raw = prefs.getString('$_prefix$projectId');
      if (raw != null && raw.isNotEmpty) {
        final decoded = jsonDecode(raw) as Map<String, dynamic>;
        final draft = CardDraft.fromJson(decoded);
        _memory[projectId] = draft;
        return draft;
      }
    } catch (_) {}
    return null;
  }

  static Future<void> clear(String projectId) async {
    _memory.remove(projectId);
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.remove('$_prefix$projectId');
    } catch (_) {}
  }
}
