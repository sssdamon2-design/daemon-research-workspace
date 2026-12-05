;; Use left Option as Meta, while keeping right Option available for
;; normal macOS character entry (for example, accented characters).
(setq mac-option-modifier 'meta
      mac-right-option-modifier nil)

(setq mac-command-modifier 'super)
(custom-set-variables
 ;; custom-set-variables was added by Custom.
 ;; If you edit it by hand, you could mess it up, so be careful.
 ;; Your init file should contain only one such instance.
 ;; If there is more than one, they won't work right.
 '(custom-enabled-themes '(whiteboard)))
(custom-set-faces
 ;; custom-set-faces was added by Custom.
 ;; If you edit it by hand, you could mess it up, so be careful.
 ;; Your init file should contain only one such instance.
 ;; If there is more than one, they won't work right.
 )


;; Research notebook and human-authored Org-roam notes.
(let ((setup (expand-file-name "~/dotfiles/skills/org-research-log/research-roam.el")))
  (when (and (file-readable-p setup) (locate-library "org-roam"))
    (load setup nil t)))
