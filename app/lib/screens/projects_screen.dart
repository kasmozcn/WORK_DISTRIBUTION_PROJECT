import 'package:flutter/material.dart';

import 'package:gorev_akis/core/api_client.dart';
import 'package:gorev_akis/core/theme.dart';
import 'package:gorev_akis/models/models.dart';
import 'package:gorev_akis/widgets/common_widgets.dart';

class ProjectsScreen extends StatefulWidget {
  const ProjectsScreen({
    super.key,
    required this.api,
    required this.currentUser,
    required this.onOpenProject,
    required this.onOpenSearch,
    required this.onOpenProfile,
    this.initialProjects,
    this.initialWaitingCount,
  });

  final ApiClient api;
  final AppUser currentUser;
  final ValueChanged<ProjectSummary> onOpenProject;
  final VoidCallback onOpenSearch;
  final VoidCallback onOpenProfile;
  final List<ProjectSummary>? initialProjects;
  final int? initialWaitingCount;

  @override
  State<ProjectsScreen> createState() => _ProjectsScreenState();
}

class _ProjectsScreenState extends State<ProjectsScreen> {
  List<ProjectSummary> _projects = [];
  int _waitingCount = 0;
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    if (widget.initialProjects != null) {
      _projects = widget.initialProjects!;
      _waitingCount = widget.initialWaitingCount ?? 0;
      _loading = false;
    } else {
      _load();
    }
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final res = await widget.api.listProjects();
      if (!mounted) return;
      setState(() {
        _projects = res.items;
        _waitingCount = res.bekleyenSayisi;
      });
    } on ApiException catch (e) {
      if (!mounted) return;
      setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _openCreateProjectDialog() async {
    final titleCtrl = TextEditingController();
    final descCtrl = TextEditingController();
    String? err;

    final created = await showDialog<bool>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDlg) => AlertDialog(
          title: const Text('Yeni Proje'),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                TextField(
                  controller: titleCtrl,
                  maxLength: 150,
                  decoration: const InputDecoration(labelText: 'Proje başlığı *'),
                ),
                const SizedBox(height: 10),
                TextField(
                  controller: descCtrl,
                  maxLines: 3,
                  decoration: const InputDecoration(labelText: 'Amaç ve konu'),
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
              onPressed: () => Navigator.of(ctx).pop(false),
              child: const Text('Vazgeç'),
            ),
            ElevatedButton(
              onPressed: () async {
                if (titleCtrl.text.trim().isEmpty) {
                  setDlg(() => err = 'Proje başlığı zorunludur.');
                  return;
                }
                try {
                  await widget.api.createProject(titleCtrl.text.trim(), descCtrl.text.trim());
                  if (ctx.mounted) Navigator.of(ctx).pop(true);
                } on ApiException catch (e) {
                  setDlg(() => err = e.message);
                }
              },
              child: const Text('Proje oluştur'),
            ),
          ],
        ),
      ),
    );
    if (created == true) {
      await _load();
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('GörevAkış'),
        actions: [
          IconButton(
            tooltip: 'Ara',
            icon: const Icon(Icons.search),
            onPressed: widget.onOpenSearch,
          ),
          Padding(
            padding: const EdgeInsets.only(right: 12),
            child: InkWell(
              borderRadius: BorderRadius.circular(24),
              onTap: widget.onOpenProfile,
              child: Padding(
                padding: const EdgeInsets.all(6),
                child: UserAvatar(name: widget.currentUser.adSoyad, size: 34),
              ),
            ),
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: _load,
        child: _loading
            ? const Center(child: CircularProgressIndicator())
            : _error != null
                ? ListView(
                    padding: const EdgeInsets.all(20),
                    children: [
                      InfoBanner(message: _error!, isError: true),
                      const SizedBox(height: 12),
                      ElevatedButton(onPressed: _load, child: const Text('Listeyi yenile')),
                    ],
                  )
                : _projects.isEmpty
                    ? ListView(
                        padding: const EdgeInsets.all(24),
                        children: [
                          const SizedBox(height: 40),
                          const Icon(Icons.folder_open_outlined, size: 56, color: GorevColors.textSecondary),
                          const SizedBox(height: 16),
                          const Text(
                            'Henüz bir proje yok. Yönetici bir proje oluşturunca burada görünür.',
                            textAlign: TextAlign.center,
                            style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600),
                          ),
                          const SizedBox(height: 20),
                          Center(
                            child: OutlinedButton(
                              onPressed: _load,
                              child: const Text('Listeyi yenile'),
                            ),
                          ),
                          if (widget.currentUser.isAdmin) ...[
                            const SizedBox(height: 12),
                            Center(
                              child: ElevatedButton.icon(
                                onPressed: _openCreateProjectDialog,
                                icon: const Icon(Icons.add),
                                label: const Text('Yeni Proje'),
                              ),
                            ),
                          ],
                        ],
                      )
                    : LayoutBuilder(
                        builder: (context, constraints) {
                          final isWide = constraints.maxWidth >= 900;
                          return SingleChildScrollView(
                            physics: const AlwaysScrollableScrollPhysics(),
                            padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                InkWell(
                                  borderRadius: BorderRadius.circular(18),
                                  onTap: () {
                                    final target = _projects.firstWhere(
                                      (p) => !p.arsivlendiMi,
                                      orElse: () => _projects.first,
                                    );
                                    widget.onOpenProject(target);
                                  },
                                  child: Container(
                                    width: double.infinity,
                                    padding: const EdgeInsets.all(18),
                                    decoration: BoxDecoration(
                                      color: GorevColors.surface,
                                      borderRadius: BorderRadius.circular(18),
                                      border: Border.all(color: GorevColors.border),
                                    ),
                                    child: Row(
                                      children: [
                                        Expanded(
                                          child: Column(
                                            crossAxisAlignment: CrossAxisAlignment.start,
                                            children: [
                                              Text(
                                                '$_waitingCount iş seni bekliyor',
                                                style: Theme.of(context).textTheme.headlineMedium,
                                              ),
                                              const SizedBox(height: 4),
                                              const Text(
                                                'Panoya geçmek için dokun',
                                                style: TextStyle(color: GorevColors.textSecondary),
                                              ),
                                            ],
                                          ),
                                        ),
                                        const Icon(Icons.arrow_forward_ios, size: 18),
                                      ],
                                    ),
                                  ),
                                ),
                                const SizedBox(height: 20),
                                Row(
                                  children: [
                                    Expanded(
                                      child: Text(
                                        'Projelerin (${_projects.length} proje)',
                                        style: Theme.of(context).textTheme.titleMedium,
                                      ),
                                    ),
                                    if (widget.currentUser.isAdmin)
                                      ElevatedButton.icon(
                                        onPressed: _openCreateProjectDialog,
                                        icon: const Icon(Icons.add, size: 18),
                                        label: const Text('Yeni Proje'),
                                      ),
                                  ],
                                ),
                                const SizedBox(height: 12),
                                if (isWide)
                                  Wrap(
                                    spacing: 14,
                                    runSpacing: 14,
                                    children: _projects
                                        .map((p) => SizedBox(
                                              width: (constraints.maxWidth - 46) / 2,
                                              child: _ProjectCard(
                                                project: p,
                                                onTap: () => widget.onOpenProject(p),
                                              ),
                                            ))
                                        .toList(),
                                  )
                                else
                                  Column(
                                    children: _projects
                                        .map((p) => Padding(
                                              padding: const EdgeInsets.only(bottom: 12),
                                              child: _ProjectCard(
                                                project: p,
                                                onTap: () => widget.onOpenProject(p),
                                              ),
                                            ))
                                        .toList(),
                                  ),
                              ],
                            ),
                          );
                        },
                      ),
      ),
    );
  }
}

class _ProjectCard extends StatelessWidget {
  const _ProjectCard({required this.project, required this.onTap});

  final ProjectSummary project;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return InkWell(
      borderRadius: BorderRadius.circular(18),
      onTap: onTap,
      child: Container(
        width: double.infinity,
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: project.uyeMi ? GorevColors.surface : const Color(0xFFECEFE7),
          borderRadius: BorderRadius.circular(18),
          border: Border.all(color: GorevColors.border),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    project.baslik,
                    style: Theme.of(context).textTheme.titleMedium,
                    overflow: TextOverflow.ellipsis,
                  ),
                ),
                const SizedBox(width: 8),
                if (project.arsivlendiMi)
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                    decoration: BoxDecoration(
                      color: GorevColors.warningBg,
                      borderRadius: BorderRadius.circular(12),
                    ),
                    child: const Text(
                      'Arşivli',
                      style: TextStyle(
                        color: GorevColors.warningText,
                        fontSize: 12,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  )
                else
                  RoleBadge(isMember: project.uyeMi),
              ],
            ),
            if (project.amacKonu.isNotEmpty) ...[
              const SizedBox(height: 6),
              Text(
                project.amacKonu,
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(color: GorevColors.textSecondary, fontSize: 13),
              ),
            ],
            const SizedBox(height: 12),
            Wrap(
              spacing: 12,
              runSpacing: 4,
              children: [
                Text(
                  '${project.yapilacakSayisi} yapılacak',
                  style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600),
                ),
                Text(
                  '${project.devamEdiyorSayisi} devam',
                  style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600),
                ),
                Text(
                  '${project.tamamlandiSayisi} bitti',
                  style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
