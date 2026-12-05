;;; research-roam.el --- Explore the research notebook in Org-roam -*- lexical-binding: t; -*-

(require 'org-roam)
(setq org-roam-directory (file-truename "~/org/research-log"))
(add-to-list 'org-roam-capture-templates
             '("h" "human research note" plain "%?"
               :target (file+head "notes/%<%Y%m%d%H%M%S>-${slug}.org"
                                  "#+title: ${title}\n")
               :unnarrowed t))
(make-directory (expand-file-name "notes" org-roam-directory) t)
(org-roam-db-autosync-mode 1)
