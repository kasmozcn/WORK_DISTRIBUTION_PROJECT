import 'package:flutter/material.dart';

import 'package:gorev_akis/core/api_client.dart';
import 'package:gorev_akis/core/theme.dart';
import 'package:gorev_akis/models/models.dart';
import 'package:gorev_akis/widgets/common_widgets.dart';

class MoveCardSheet extends StatefulWidget {
  const MoveCardSheet({
    super.key,
    required this.api,
    required this.card,
  });

  final ApiClient api;
  final TaskCard card;

  @override
  State<MoveCardSheet> createState() => _MoveCardSheetState();
}

class _MoveCardSheetState extends State<MoveCardSheet> {
  bool _confirmingDelete = false;
  bool _busy = false;
  String? _errorMsg;

  // KRITIK KURAL (A8/A10):
  // Arsivle YALNIZCA Tamamlandi kartta; Sil YALNIZCA Yapilacak / Olusturuldu / Arsivlendi kartta.
  // Ikisi ASLA ayni kartta birlikte sunulmaz.
  bool get _canArchive => widget.card.durum == 'Tamamlandi';
  bool get _canDelete =>
      widget.card.durum == 'Yapilacak' ||
      widget.card.durum == 'Olusturuldu' ||
      widget.card.durum == 'Arsivlendi';

  bool _isAllowedTarget(String targetApiKey) {
    final cur = widget.card.durum;
    if (cur == targetApiKey) return false;
    if (cur == 'Yapilacak' && targetApiKey == 'Devam Ediyor') return true;
    if (cur == 'Devam Ediyor' && (targetApiKey == 'Yapilacak' || targetApiKey == 'Tamamlandi')) {
      return true;
    }
    if (cur == 'Tamamlandi' && targetApiKey == 'Devam Ediyor') return true;
    return false;
  }

  Future<void> _onSelectColumn(String targetApiKey) async {
    if (widget.card.durum == targetApiKey) return;
    if (widget.card.durum == 'Yapilacak' && targetApiKey == 'Tamamlandi') {
      setState(() => _errorMsg = 'Kart önce Devam Ediyor sütununa taşınmalı.');
      return;
    }
    if (!_isAllowedTarget(targetApiKey)) {
      setState(() => _errorMsg = 'Bu sütuna doğrudan geçiş yapılamaz.');
      return;
    }
    setState(() {
      _busy = true;
      _errorMsg = null;
    });
    try {
      await widget.api.moveCard(
        widget.card.id,
        hedefDurum: targetApiKey,
        expectedVersion: widget.card.versiyon,
      );
      if (mounted) Navigator.of(context).pop(true);
    } on ApiException catch (e) {
      if (mounted) setState(() => _errorMsg = e.message);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _onArchive() async {
    setState(() {
      _busy = true;
      _errorMsg = null;
    });
    try {
      await widget.api.archiveCard(widget.card.id);
      if (mounted) Navigator.of(context).pop(true);
    } on ApiException catch (e) {
      if (mounted) setState(() => _errorMsg = e.message);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _onConfirmDelete() async {
    setState(() {
      _busy = true;
      _errorMsg = null;
    });
    try {
      await widget.api.deleteCard(widget.card.id);
      if (mounted) Navigator.of(context).pop(true);
    } on ApiException catch (e) {
      if (mounted) setState(() => _errorMsg = e.message);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: const BoxDecoration(
        color: GorevColors.surface,
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
      padding: EdgeInsets.fromLTRB(
        20,
        20,
        20,
        20 + MediaQuery.of(context).viewInsets.bottom,
      ),
      child: SingleChildScrollView(
        child: _confirmingDelete ? _buildDeleteConfirm() : _buildMoveOptions(),
      ),
    );
  }

  Widget _buildMoveOptions() {
    const targets = [
      ('Yapilacak', 'Yapılacak'),
      ('Devam Ediyor', 'Devam Ediyor'),
      ('Tamamlandi', 'Tamamlandı'),
    ];
    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(
          widget.card.baslik,
          style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
        ),
        const SizedBox(height: 6),
        Text(
          'Şu an: ${displayStatusLabel(widget.card.durum)}',
          style: const TextStyle(color: GorevColors.textSecondary, fontSize: 13),
        ),
        const SizedBox(height: 16),
        const Text(
          'Bu işle ne yapalım?',
          style: TextStyle(fontSize: 20, fontWeight: FontWeight.w800),
        ),
        const SizedBox(height: 12),
        Row(
          children: targets.map((t) {
            final key = t.$1;
            final label = t.$2;
            final isCurrent = widget.card.durum == key;
            final allowed = _isAllowedTarget(key);
            return Expanded(
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 4),
                child: InkWell(
                  borderRadius: BorderRadius.circular(14),
                  onTap: _busy ? null : () => _onSelectColumn(key),
                  child: Container(
                    constraints: const BoxConstraints(minHeight: 72),
                    padding: const EdgeInsets.all(10),
                    decoration: BoxDecoration(
                      color: allowed
                          ? GorevColors.limeAccent
                          : isCurrent
                              ? GorevColors.columnBg
                              : const Color(0xFFF0F1EC),
                      borderRadius: BorderRadius.circular(14),
                      border: Border.all(
                        color: allowed ? GorevColors.forestDark : GorevColors.border,
                        width: allowed ? 1.8 : 1,
                      ),
                    ),
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        Text(
                          label,
                          textAlign: TextAlign.center,
                          style: TextStyle(
                            color: allowed || isCurrent
                                ? GorevColors.forestDark
                                : GorevColors.textSecondary,
                            fontWeight: FontWeight.w700,
                            fontSize: 13,
                          ),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          isCurrent
                              ? 'Şu an burada'
                              : allowed
                                  ? 'Taşı'
                                  : 'Engelli',
                          style: const TextStyle(fontSize: 11, color: GorevColors.textSecondary),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
            );
          }).toList(),
        ),
        if (_errorMsg != null) ...[
          const SizedBox(height: 12),
          InfoBanner(message: _errorMsg!, isError: true),
        ],
        const SizedBox(height: 16),
        if (_canArchive)
          OutlinedButton.icon(
            key: const Key('move_sheet_archive_button'),
            onPressed: _busy ? null : _onArchive,
            icon: const Icon(Icons.archive_outlined),
            label: const Text('Arşivle'),
          ),
        if (_canDelete)
          OutlinedButton.icon(
            key: const Key('move_sheet_delete_button'),
            style: OutlinedButton.styleFrom(
              backgroundColor: GorevColors.dangerBg,
              foregroundColor: GorevColors.dangerText,
              side: BorderSide(color: GorevColors.dangerText.withValues(alpha: 0.4)),
            ),
            onPressed: _busy ? null : () => setState(() => _confirmingDelete = true),
            icon: const Icon(Icons.delete_outline),
            label: const Text('Sil'),
          ),
        const SizedBox(height: 8),
        TextButton(
          onPressed: _busy ? null : () => Navigator.of(context).pop(false),
          child: const Text('Vazgeç'),
        ),
      ],
    );
  }

  // KRITIK KURAL (IOG-09 / A8 / A9):
  // Silme onayinda yorum ve alt gorev sayilari gosterilir;
  // YALNIZCA "Isi sil" ve "Vazgec, silme" dugmeleri bulunur (Arsivle dugmesi ve arsiv cumlesi YOK!).
  Widget _buildDeleteConfirm() {
    final commentCount = widget.card.yorumlar.isNotEmpty
        ? widget.card.yorumlar.length
        : widget.card.yorumSayisi;
    final subtaskCount = widget.card.altGorevler.isNotEmpty
        ? widget.card.altGorevler.length
        : widget.card.altGorevSayisi;

    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const Text(
          'Bu işi kalıcı olarak silmek istediğine emin misin?',
          style: TextStyle(fontSize: 19, fontWeight: FontWeight.w800),
        ),
        const SizedBox(height: 10),
        Container(
          padding: const EdgeInsets.all(14),
          decoration: BoxDecoration(
            color: GorevColors.dangerBg,
            borderRadius: BorderRadius.circular(14),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                widget.card.baslik,
                style: const TextStyle(
                  fontWeight: FontWeight.w700,
                  color: GorevColors.dangerText,
                ),
              ),
              const SizedBox(height: 6),
              Text(
                '$commentCount yorumu ve $subtaskCount alt görevi var. Silinen iş geri getirilemez.',
                style: const TextStyle(color: GorevColors.dangerText, fontSize: 14),
              ),
            ],
          ),
        ),
        if (_errorMsg != null) ...[
          const SizedBox(height: 12),
          InfoBanner(message: _errorMsg!, isError: true),
        ],
        const SizedBox(height: 16),
        ElevatedButton(
          key: const Key('confirm_delete_card_button'),
          style: ElevatedButton.styleFrom(
            backgroundColor: GorevColors.dangerText,
            foregroundColor: Colors.white,
          ),
          onPressed: _busy ? null : _onConfirmDelete,
          child: const Text('İşi sil'),
        ),
        const SizedBox(height: 8),
        OutlinedButton(
          key: const Key('cancel_delete_card_button'),
          onPressed: _busy ? null : () => setState(() => _confirmingDelete = false),
          child: const Text('Vazgeç, silme'),
        ),
      ],
    );
  }
}
