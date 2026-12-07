import 'package:flutter/material.dart';

import 'package:gorev_akis/core/api_client.dart';
import 'package:gorev_akis/core/theme.dart';
import 'package:gorev_akis/models/models.dart';
import 'package:gorev_akis/widgets/common_widgets.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({
    super.key,
    required this.api,
    required this.onLoggedIn,
    this.initialInviteToken,
    this.initialResetToken,
  });

  final ApiClient api;
  final void Function(String token, AppUser user) onLoggedIn;
  final String? initialInviteToken;
  final String? initialResetToken;

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _emailCtrl = TextEditingController();
  final _passCtrl = TextEditingController();
  bool _obscure = true;
  bool _loading = false;
  String? _errorMsg;

  @override
  void initState() {
    super.initState();
    if (widget.initialInviteToken != null && widget.initialInviteToken!.isNotEmpty) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        _openInviteAcceptDialog(widget.initialInviteToken!);
      });
    } else if (widget.initialResetToken != null && widget.initialResetToken!.isNotEmpty) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        _openForgotPasswordDialog(initialToken: widget.initialResetToken);
      });
    }
  }

  @override
  void dispose() {
    _emailCtrl.dispose();
    _passCtrl.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final email = _emailCtrl.text.trim();
    final pass = _passCtrl.text;
    if (email.isEmpty || pass.isEmpty) {
      setState(() {
        _errorMsg = 'E-posta ve şifre alanlarını doldurun.';
      });
      return;
    }
    setState(() {
      _loading = true;
      _errorMsg = null;
    });
    try {
      final res = await widget.api.login(email, pass);
      widget.onLoggedIn(res.token, res.user);
    } on ApiException catch (e) {
      setState(() {
        if (e.statusCode == 401) {
          _errorMsg =
              "E-posta ve şifre eşleşmedi. Şifreni yeniden yaz; hatırlamıyorsan 'Şifremi unuttum'a bas.";
        } else {
          _errorMsg = e.message;
        }
      });
    } finally {
      if (mounted) {
        setState(() => _loading = false);
      }
    }
  }

  Future<void> _openKvkkDialog() async {
    KvkkInfo? info;
    String? err;
    try {
      info = await widget.api.getKvkk();
    } on ApiException catch (e) {
      err = e.message;
    }
    if (!mounted) return;
    await showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('KVKK Aydınlatma Metni'),
        content: SingleChildScrollView(
          child: err != null
              ? Text(err)
              : Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Text(
                      'Veri Sorumlusu: ${info!.veriSorumlusu}',
                      style: const TextStyle(fontWeight: FontWeight.w700),
                    ),
                    const SizedBox(height: 8),
                    Text('İşleme Amacı: ${info.islemeAmaci}'),
                    const SizedBox(height: 8),
                    Text('Saklama Süresi: ${info.saklamaSuresi}'),
                    const SizedBox(height: 8),
                    Text('Veri Aktarımı: ${info.veriAktarimi}'),
                    const SizedBox(height: 10),
                    const Text(
                      'KVKK Madde 11 Haklarınız:',
                      style: TextStyle(fontWeight: FontWeight.w700),
                    ),
                    const SizedBox(height: 4),
                    ...info.haklar.map((h) => Padding(
                          padding: const EdgeInsets.only(bottom: 4),
                          child: Text('• $h'),
                        )),
                  ],
                ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(),
            child: const Text('Kapat'),
          ),
        ],
      ),
    );
  }

  Future<void> _openForgotPasswordDialog({String? initialToken}) async {
    final mailCtrl = TextEditingController(text: _emailCtrl.text.trim());
    final tokenCtrl = TextEditingController(text: initialToken ?? '');
    final newPassCtrl = TextEditingController();
    bool stepConfirm = initialToken != null && initialToken.isNotEmpty;
    String? feedback;
    bool isErr = false;

    await showDialog<void>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDlg) => AlertDialog(
          title: Text(stepConfirm ? 'Yeni şifre belirle' : 'Şifremi unuttum'),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                if (!stepConfirm) ...[
                  const Text(
                    'Kurumsal e-posta adresinizi girin; tek kullanımlık sıfırlama bağlantısı kurum içi e-posta adresinize gönderilir.',
                  ),
                  const SizedBox(height: 12),
                  TextField(
                    controller: mailCtrl,
                    decoration: const InputDecoration(labelText: 'E-posta'),
                    keyboardType: TextInputType.emailAddress,
                  ),
                ] else ...[
                  const Text(
                    'E-postanızdaki sıfırlama kodunu ve en az 8 karakter, en az 1 rakam içeren yeni şifrenizi girin.',
                  ),
                  const SizedBox(height: 12),
                  TextField(
                    controller: tokenCtrl,
                    decoration: const InputDecoration(labelText: 'Sıfırlama Kodu'),
                  ),
                  const SizedBox(height: 10),
                  TextField(
                    controller: newPassCtrl,
                    obscureText: true,
                    decoration: const InputDecoration(labelText: 'Yeni Şifre'),
                  ),
                ],
                if (feedback != null) ...[
                  const SizedBox(height: 12),
                  InfoBanner(message: feedback!, isError: isErr),
                ],
              ],
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => setDlg(() {
                stepConfirm = !stepConfirm;
                feedback = null;
              }),
              child: Text(stepConfirm ? 'Kod iste' : 'Kodum var'),
            ),
            TextButton(
              onPressed: () => Navigator.of(ctx).pop(),
              child: const Text('Kapat'),
            ),
            ElevatedButton(
              onPressed: () async {
                try {
                  if (!stepConfirm) {
                    final msg = await widget.api.requestPasswordReset(mailCtrl.text);
                    setDlg(() {
                      feedback = msg;
                      isErr = false;
                      stepConfirm = true;
                    });
                  } else {
                    final msg = await widget.api.confirmPasswordReset(
                      tokenCtrl.text,
                      newPassCtrl.text,
                    );
                    setDlg(() {
                      feedback = msg;
                      isErr = false;
                    });
                  }
                } on ApiException catch (e) {
                  setDlg(() {
                    feedback = e.message;
                    isErr = true;
                  });
                }
              },
              child: Text(stepConfirm ? 'Şifreyi güncelle' : 'Bağlantı gönder'),
            ),
          ],
        ),
      ),
    );
  }

  Future<void> _openInviteAcceptDialog(String token) async {
    final tokenCtrl = TextEditingController(text: token);
    final nameCtrl = TextEditingController();
    final phoneCtrl = TextEditingController();
    final passCtrl = TextEditingController();
    String? err;

    await showDialog<void>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDlg) => AlertDialog(
          title: const Text('Davetle Katıl'),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                TextField(
                  controller: tokenCtrl,
                  decoration: const InputDecoration(labelText: 'Davet Kodu'),
                ),
                const SizedBox(height: 10),
                TextField(
                  controller: nameCtrl,
                  decoration: const InputDecoration(labelText: 'Ad Soyad'),
                ),
                const SizedBox(height: 10),
                TextField(
                  controller: phoneCtrl,
                  decoration: const InputDecoration(labelText: 'Telefon (isteğe bağlı)'),
                ),
                const SizedBox(height: 10),
                TextField(
                  controller: passCtrl,
                  obscureText: true,
                  decoration: const InputDecoration(
                    labelText: 'Şifre (en az 8 karakter ve 1 rakam)',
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
            TextButton(
              onPressed: () => Navigator.of(ctx).pop(),
              child: const Text('Vazgeç'),
            ),
            ElevatedButton(
              onPressed: () async {
                try {
                  final res = await widget.api.acceptInvite(
                    inviteToken: tokenCtrl.text,
                    adSoyad: nameCtrl.text,
                    parola: passCtrl.text,
                    telefon: phoneCtrl.text,
                  );
                  if (ctx.mounted) Navigator.of(ctx).pop();
                  widget.onLoggedIn(res.token, res.user);
                } on ApiException catch (e) {
                  setDlg(() => err = e.message);
                }
              },
              child: const Text('Hesabı etkinleştir'),
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: GorevColors.forestDark,
      body: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 460),
            child: SingleChildScrollView(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Padding(
                    padding: const EdgeInsets.symmetric(vertical: 20, horizontal: 8),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          'GörevAkış',
                          style: TextStyle(
                            color: Colors.white,
                            fontSize: 30,
                            fontWeight: FontWeight.w800,
                          ),
                        ),
                        const SizedBox(height: 6),
                        Text(
                          'Ekibin işleri tek yerde. Kimde ne var, herkes görür.',
                          style: TextStyle(
                            color: Colors.white.withValues(alpha: 0.85),
                            fontSize: 15,
                          ),
                        ),
                      ],
                    ),
                  ),
                  Container(
                    padding: const EdgeInsets.all(24),
                    decoration: BoxDecoration(
                      color: GorevColors.surface,
                      borderRadius: BorderRadius.circular(24),
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        Text(
                          'Tekrar hoş geldin',
                          style: Theme.of(context).textTheme.headlineMedium,
                        ),
                        const SizedBox(height: 20),
                        TextField(
                          key: const Key('login_email_field'),
                          controller: _emailCtrl,
                          keyboardType: TextInputType.emailAddress,
                          textInputAction: TextInputAction.next,
                          decoration: const InputDecoration(
                            labelText: 'E-posta',
                            hintText: 'ad@ahsatech.local',
                          ),
                        ),
                        const SizedBox(height: 14),
                        TextField(
                          key: const Key('login_password_field'),
                          controller: _passCtrl,
                          obscureText: _obscure,
                          textInputAction: TextInputAction.done,
                          onSubmitted: (_) => _submit(),
                          decoration: InputDecoration(
                            labelText: 'Şifre',
                            suffixIcon: IconButton(
                              tooltip: _obscure ? 'Göster' : 'Gizle',
                              icon: Icon(
                                _obscure ? Icons.visibility_outlined : Icons.visibility_off_outlined,
                              ),
                              onPressed: () => setState(() => _obscure = !_obscure),
                            ),
                          ),
                        ),
                        Align(
                          alignment: Alignment.centerRight,
                          child: TextButton(
                            onPressed: () => _openForgotPasswordDialog(),
                            child: const Text('Şifremi unuttum'),
                          ),
                        ),
                        if (_errorMsg != null) ...[
                          InfoBanner(message: _errorMsg!, isError: true),
                          const SizedBox(height: 14),
                        ],
                        ElevatedButton(
                          key: const Key('login_submit_button'),
                          style: ElevatedButton.styleFrom(
                            backgroundColor: GorevColors.limeAccent,
                            foregroundColor: GorevColors.forestDark,
                            minimumSize: const Size(double.infinity, 50),
                          ),
                          onPressed: _loading ? null : _submit,
                          child: _loading
                              ? const SizedBox(
                                  width: 20,
                                  height: 20,
                                  child: CircularProgressIndicator(strokeWidth: 2),
                                )
                              : const Text('Giriş yap →'),
                        ),
                        const SizedBox(height: 16),
                        const Text(
                          'Davet e-postası geldiyse oradaki bağlantıyla katıl.',
                          textAlign: TextAlign.center,
                          style: TextStyle(color: GorevColors.textSecondary, fontSize: 13),
                        ),
                        const SizedBox(height: 6),
                        Row(
                          mainAxisAlignment: MainAxisAlignment.center,
                          children: const [
                            Icon(Icons.lock_outline, size: 15, color: GorevColors.textSecondary),
                            SizedBox(width: 6),
                            Flexible(
                              child: Text(
                                'Veriler AhsaTech sunucusunda kalır',
                                style: TextStyle(color: GorevColors.textSecondary, fontSize: 13),
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 8),
                        Center(
                          child: TextButton(
                            key: const Key('kvkk_link_button'),
                            onPressed: _openKvkkDialog,
                            child: const Text('KVKK Aydınlatma Metni'),
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
