import 'package:flutter/material.dart';

import 'package:gorev_akis/core/api_client.dart';
import 'package:gorev_akis/core/draft_store.dart';
import 'package:gorev_akis/core/theme.dart';
import 'package:gorev_akis/models/models.dart';
import 'package:gorev_akis/widgets/common_widgets.dart';

class NewCardScreen extends StatefulWidget {
  const NewCardScreen({
    super.key,
    required this.api,
    required this.project,
    required this.currentUser,
  });

  final ApiClient api;
  final ProjectDetail project;
  final AppUser currentUser;

  @override
  State<NewCardScreen> createState() => _NewCardScreenState();
}

class _NewCardScreenState extends State<NewCardScreen> {
  final _titleCtrl = TextEditingController();
  final _noteCtrl = TextEditingController();
  late String _clientRequestId;
  String? _selectedAssigneeId;
  DateTime? _selectedDueDate;
  bool _submitting = false;
  String? _errorMsg;
  bool _networkDisconnected = false;

  @override
  void initState() {
    super.initState();
    _clientRequestId = DraftStore.newRequestId();
    _restoreDraft();
  }

  Future<void> _restoreDraft() async {
    final draft = await DraftStore.load(widget.project.id);
    if (draft != null && mounted) {
      setState(() {
        _clientRequestId = draft.clientRequestId;
        _titleCtrl.text = draft.baslik;
        _noteCtrl.text = draft.notMetni;
        _selectedAssigneeId = draft.sorumluId;
        if (draft.sonTarihIso != null) {
          _selectedDueDate = DateTime.tryParse(draft.sonTarihIso!);
        }
      });
    }
  }

  Future<void> _persistDraft() async {
    await DraftStore.save(
      widget.project.id,
      CardDraft(
        clientRequestId: _clientRequestId,
        baslik: _titleCtrl.text,
        notMetni: _noteCtrl.text,
        sorumluId: _selectedAssigneeId,
        sonTarihIso: _selectedDueDate?.toIso8601String(),
      ),
    );
  }

  @override
  void dispose() {
    _titleCtrl.dispose();
    _noteCtrl.dispose();
    super.dispose();
  }

  Future<void> _pickDate() async {
    final now = DateTime.now();
    final pickedDate = await showDatePicker(
      context: context,
      initialDate: _selectedDueDate ?? now.add(const Duration(days: 1)),
      firstDate: DateTime(now.year, now.month, now.day),
      lastDate: now.add(const Duration(days: 365 * 2)),
    );
    if (pickedDate == null || !mounted) return;
    final pickedTime = await showTimePicker(
      context: context,
      initialTime: const TimeOfDay(hour: 17, minute: 0),
    );
    final time = pickedTime ?? const TimeOfDay(hour: 17, minute: 0);
    final combined = DateTime(
      pickedDate.year,
      pickedDate.month,
      pickedDate.day,
      time.hour,
      time.minute,
    );
    if (combined.isBefore(DateTime.now())) {
      setState(() => _errorMsg = 'Son tarih geçmiş bir zaman olamaz.');
      return;
    }
    setState(() {
      _selectedDueDate = combined;
      _errorMsg = null;
    });
    await _persistDraft();
  }

  Future<void> _submit() async {
    final title = _titleCtrl.text.trim();
    if (title.isEmpty) {
      setState(() => _errorMsg = 'Görev başlığı zorunludur.');
      return;
    }
    if (title.length > 100) {
      setState(() => _errorMsg = 'Görev başlığı en fazla 100 karakter olabilir.');
      return;
    }
    if (_selectedDueDate != null && _selectedDueDate!.isBefore(DateTime.now())) {
      setState(() => _errorMsg = 'Son tarih geçmiş bir zaman olamaz.');
      return;
    }

    await _persistDraft();

    setState(() {
      _submitting = true;
      _errorMsg = null;
      _networkDisconnected = false;
    });
    try {
      await widget.api.createCard(
        projectId: widget.project.id,
        baslik: title,
        notMetni: _noteCtrl.text.trim(),
        sorumluId: _selectedAssigneeId,
        sonTarih: _selectedDueDate,
        clientRequestId: _clientRequestId,
      );
      await DraftStore.clear(widget.project.id);
      if (mounted) Navigator.of(context).pop(true);
    } on ApiException catch (e) {
      if (!mounted) return;
      setState(() {
        if (e.isNetworkError) {
          _networkDisconnected = true;
          _errorMsg =
              'Bağlantı koptu — İşin eklenip eklenmediğini bilemiyoruz. Bağlantı gelince önce panoya bak; iş orada yoksa yeniden ekle. Yazdıkların duruyor.';
        } else {
          _errorMsg = e.message;
        }
      });
    } finally {
      if (mounted) setState(() => _submitting = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final assigneeName = _selectedAssigneeId == null
        ? null
        : widget.project.uyeler
            .where((m) => m.kullaniciId == _selectedAssigneeId)
            .map((m) => m.adSoyad)
            .firstOrNull;

    return Scaffold(
      appBar: AppBar(
        leading: IconButton(
          tooltip: 'Geri',
          icon: const Icon(Icons.arrow_back),
          onPressed: () => Navigator.of(context).maybePop(),
        ),
        title: Text('Yeni iş • ${widget.project.baslik}'),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 640),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                TextField(
                  key: const Key('new_card_title_field'),
                  controller: _titleCtrl,
                  maxLength: 100,
                  onChanged: (_) => _persistDraft(),
                  decoration: const InputDecoration(
                    labelText: 'Görev başlığı (en fazla 100 karakter) *',
                    hintText: 'Örn: Yedekleme betiğini güncelle',
                  ),
                ),
                const SizedBox(height: 12),
                TextField(
                  key: const Key('new_card_note_field'),
                  controller: _noteCtrl,
                  maxLines: 3,
                  onChanged: (_) => _persistDraft(),
                  decoration: const InputDecoration(
                    labelText: '+ Not ekle',
                    hintText: 'İsteğe bağlı açıklama',
                  ),
                ),
                const SizedBox(height: 16),
                const Text('Kime?', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 15)),
                const SizedBox(height: 8),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    ChoiceChip(
                      label: const Text('Sonra seçilecek'),
                      selected: _selectedAssigneeId == null,
                      onSelected: (_) {
                        setState(() => _selectedAssigneeId = null);
                        _persistDraft();
                      },
                    ),
                    ChoiceChip(
                      label: const Text('Ben'),
                      selected: _selectedAssigneeId == widget.currentUser.id,
                      onSelected: (_) {
                        setState(() => _selectedAssigneeId = widget.currentUser.id);
                        _persistDraft();
                      },
                    ),
                    ...widget.project.uyeler.map((m) => ChoiceChip(
                          label: Text(initialsFor(m.adSoyad)),
                          selected: _selectedAssigneeId == m.kullaniciId,
                          onSelected: (_) {
                            setState(() => _selectedAssigneeId = m.kullaniciId);
                            _persistDraft();
                          },
                        )),
                  ],
                ),
                const SizedBox(height: 16),
                const Text('Ne zamana?', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 15)),
                const SizedBox(height: 8),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    OutlinedButton.icon(
                      onPressed: _pickDate,
                      icon: const Icon(Icons.schedule),
                      label: Text(
                        _selectedDueDate == null
                            ? 'Gün ve saat seç'
                            : formatDateShort(_selectedDueDate),
                      ),
                    ),
                    if (_selectedDueDate != null)
                      TextButton(
                        onPressed: () {
                          setState(() => _selectedDueDate = null);
                          _persistDraft();
                        },
                        child: const Text('Tarihi temizle'),
                      ),
                  ],
                ),
                const SizedBox(height: 16),
                // KRITIK KURAL (A6/A7): "Hangi sutun?" alaninda YALNIZCA "✓ Yapılacak" yer alir.
                const Text('Hangi sütun?', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 15)),
                const SizedBox(height: 8),
                Align(
                  alignment: Alignment.centerLeft,
                  child: Container(
                    key: const Key('new_card_only_yapilacak_chip'),
                    padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
                    decoration: BoxDecoration(
                      color: GorevColors.limeSoft,
                      borderRadius: BorderRadius.circular(14),
                      border: Border.all(color: GorevColors.forestDark, width: 1.5),
                    ),
                    child: const Text(
                      '✓ Yapılacak',
                      style: TextStyle(
                        color: GorevColors.forestDark,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ),
                ),
                const SizedBox(height: 14),
                Text(
                  assigneeName != null
                      ? '$assigneeName kişisine haber verilecek.'
                      : 'Sorumlu seçilmezse kart panoda sahipsiz olarak açılır.',
                  style: const TextStyle(color: GorevColors.textSecondary, fontSize: 13),
                ),
                if (_errorMsg != null) ...[
                  const SizedBox(height: 12),
                  InfoBanner(
                    key: _networkDisconnected ? const Key('offline_draft_banner') : null,
                    message: _errorMsg!,
                    isError: true,
                  ),
                ],
                const SizedBox(height: 20),
                ElevatedButton(
                  key: const Key('new_card_submit_button'),
                  onPressed: _submitting ? null : _submit,
                  child: _submitting
                      ? const SizedBox(
                          width: 20,
                          height: 20,
                          child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
                        )
                      : Text(_networkDisconnected ? 'Yeniden dene →' : 'İşi ekle →'),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
