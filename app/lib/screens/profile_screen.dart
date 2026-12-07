import 'package:flutter/material.dart';

import 'package:gorev_akis/core/api_client.dart';
import 'package:gorev_akis/core/theme.dart';
import 'package:gorev_akis/models/models.dart';
import 'package:gorev_akis/widgets/common_widgets.dart';

class ProfileScreen extends StatefulWidget {
  const ProfileScreen({
    super.key,
    required this.api,
    required this.user,
    required this.onUserUpdated,
    required this.onLogout,
  });

  final ApiClient api;
  final AppUser user;
  final ValueChanged<AppUser> onUserUpdated;
  final VoidCallback onLogout;

  @override
  State<ProfileScreen> createState() => _ProfileScreenState();
}

class _ProfileScreenState extends State<ProfileScreen> {
  late final TextEditingController _nameCtrl;
  late final TextEditingController _phoneCtrl;
  late final TextEditingController _emailCtrl;
  late bool _assignNotify;
  late bool _dueNotify;
  bool _saving = false;
  String? _feedback;
  bool _isError = false;

  @override
  void initState() {
    super.initState();
    _nameCtrl = TextEditingController(text: widget.user.adSoyad);
    _phoneCtrl = TextEditingController(text: widget.user.telefon ?? '');
    _emailCtrl = TextEditingController(text: widget.user.eposta);
    _assignNotify = widget.user.atamaBildirimiAcik;
    _dueNotify = widget.user.teslimBildirimiAcik;
  }

  @override
  void dispose() {
    _nameCtrl.dispose();
    _phoneCtrl.dispose();
    _emailCtrl.dispose();
    super.dispose();
  }

  Future<void> _saveProfile() async {
    setState(() {
      _saving = true;
      _feedback = null;
    });
    try {
      final updated = await widget.api.updateProfile(
        adSoyad: _nameCtrl.text.trim(),
        telefon: _phoneCtrl.text.trim(),
        atamaBildirimiAcik: _assignNotify,
        teslimBildirimiAcik: _dueNotify,
      );
      widget.onUserUpdated(updated);
      if (mounted) {
        setState(() {
          _feedback = 'Profil bilgileriniz kaydedildi.';
          _isError = false;
        });
      }
    } on ApiException catch (e) {
      if (mounted) {
        setState(() {
          _feedback = e.message;
          _isError = true;
        });
      }
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  Future<void> _openChangePasswordDialog() async {
    final curCtrl = TextEditingController();
    final newCtrl = TextEditingController();
    String? err;

    await showDialog<void>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDlg) => AlertDialog(
          title: const Text('Şifre değiştir'),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                TextField(
                  controller: curCtrl,
                  obscureText: true,
                  decoration: const InputDecoration(labelText: 'Mevcut şifre'),
                ),
                const SizedBox(height: 10),
                TextField(
                  controller: newCtrl,
                  obscureText: true,
                  decoration: const InputDecoration(
                    labelText: 'Yeni şifre (en az 8 karakter, 1 rakam)',
                  ),
                ),
                if (err != null) ...[
                  const SizedBox(height: 10),
                  InfoBanner(message: err!, isError: true),
                ],
              ],
            ),
          ),
          actions: [
            TextButton(onPressed: () => Navigator.of(ctx).pop(), child: const Text('Vazgeç')),
            ElevatedButton(
              onPressed: () async {
                try {
                  final msg = await widget.api.changePassword(curCtrl.text, newCtrl.text);
                  if (ctx.mounted) Navigator.of(ctx).pop();
                  if (mounted) {
                    setState(() {
                      _feedback = msg;
                      _isError = false;
                    });
                  }
                } on ApiException catch (e) {
                  setDlg(() => err = e.message);
                }
              },
              child: const Text('Güncelle'),
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        leading: IconButton(
          tooltip: 'Geri',
          icon: const Icon(Icons.arrow_back),
          onPressed: () => Navigator.of(context).maybePop(),
        ),
        title: const Text('Profil'),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 560),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Center(child: UserAvatar(name: widget.user.adSoyad, size: 68)),
                const SizedBox(height: 10),
                Text(
                  widget.user.adSoyad,
                  textAlign: TextAlign.center,
                  style: Theme.of(context).textTheme.titleLarge,
                ),
                Text(
                  '${widget.user.isAdmin ? "Yönetici" : "Üye"} • AhsaTech',
                  textAlign: TextAlign.center,
                  style: const TextStyle(color: GorevColors.textSecondary),
                ),
                const SizedBox(height: 20),
                TextField(
                  controller: _nameCtrl,
                  decoration: const InputDecoration(labelText: 'Ad Soyad'),
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: _phoneCtrl,
                  decoration: const InputDecoration(labelText: 'Telefon'),
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: _emailCtrl,
                  readOnly: true,
                  decoration: const InputDecoration(
                    labelText: 'E-posta (kilitli)',
                    suffixIcon: Icon(Icons.lock_outline),
                    helperText: 'Kayıtlı e-postanı sadece yönetici değiştirebilir.',
                  ),
                ),
                const SizedBox(height: 16),
                OutlinedButton.icon(
                  onPressed: _openChangePasswordDialog,
                  icon: const Icon(Icons.key_outlined),
                  label: const Text('Şifre değiştir'),
                ),
                const SizedBox(height: 16),
                SwitchListTile(
                  title: const Text('Bana iş verildiğinde'),
                  value: _assignNotify,
                  onChanged: (v) => setState(() => _assignNotify = v),
                ),
                SwitchListTile(
                  title: const Text('Teslim saati yaklaşınca'),
                  value: _dueNotify,
                  onChanged: (v) => setState(() => _dueNotify = v),
                ),
                if (_feedback != null) ...[
                  const SizedBox(height: 12),
                  InfoBanner(message: _feedback!, isError: _isError),
                ],
                const SizedBox(height: 16),
                ElevatedButton(
                  onPressed: _saving ? null : _saveProfile,
                  child: const Text('Değişiklikleri kaydet'),
                ),
                const SizedBox(height: 12),
                OutlinedButton.icon(
                  style: OutlinedButton.styleFrom(
                    foregroundColor: GorevColors.dangerText,
                    side: BorderSide(color: GorevColors.dangerText.withValues(alpha: 0.4)),
                  ),
                  onPressed: () async {
                    await widget.api.logout();
                    widget.onLogout();
                  },
                  icon: const Icon(Icons.logout),
                  label: const Text('Çıkış yap'),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
