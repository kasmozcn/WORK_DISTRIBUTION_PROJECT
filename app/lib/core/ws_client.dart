import 'dart:async';
import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:web_socket_channel/web_socket_channel.dart';

import 'package:gorev_akis/core/api_client.dart';

class ProjectRealtimeClient {
  ProjectRealtimeClient({required this.api});

  final ApiClient api;
  WebSocketChannel? _channel;
  StreamSubscription<dynamic>? _sub;

  Uri _wsUri(String projectId, String ticket) {
    if (kIsWeb && api.baseUrl.startsWith('/')) {
      final loc = Uri.base;
      final scheme = loc.scheme == 'https' ? 'wss' : 'ws';
      return Uri(
        scheme: scheme,
        host: loc.host,
        port: loc.port,
        path: '${api.baseUrl}/ws/projects/$projectId',
        queryParameters: {'ticket': ticket},
      );
    }
    final parsed = Uri.parse(api.baseUrl);
    final scheme = parsed.scheme == 'https' ? 'wss' : 'ws';
    return parsed.replace(
      scheme: scheme,
      path: '${parsed.path}/ws/projects/$projectId',
      queryParameters: {'ticket': ticket},
    );
  }

  Future<void> connect(
    String projectId,
    void Function(Map<String, dynamic> event) onEvent,
  ) async {
    await disconnect();
    try {
      final ticket = await api.createWsTicket();
      final uri = _wsUri(projectId, ticket);
      _channel = WebSocketChannel.connect(uri);
      _sub = _channel!.stream.listen(
        (raw) {
          if (raw is String) {
            try {
              final decoded = jsonDecode(raw);
              if (decoded is Map<String, dynamic>) {
                onEvent(decoded);
              }
            } catch (_) {}
          }
        },
        onError: (_) {},
        cancelOnError: false,
      );
    } catch (_) {
      // Realtime baglanti basarisiz olursa uygulama REST ile calismaya devam eder
    }
  }

  Future<void> disconnect() async {
    await _sub?.cancel();
    _sub = null;
    await _channel?.sink.close();
    _channel = null;
  }
}
