from __future__ import annotations

"""
translations.pytranslations.py
────────────────────────────────────────────────────────────────────────────
Central translation store for the Shop Manager app.

Usage
─────
    from translations import tr, set_language, get_language

    # On app startup (after reading settings):
    set_language("ar")          # "en", "fr", or "ar"

    # In any view:
    ctk.CTkLabel(parent, text=tr("Save"))

    # RTL flag (for layout mirroring):
    from translations import is_rtl
    if is_rtl():
        anchor = "e"
────────────────────────────────────────────────────────────────────────────
"""


# ── Language-change observer system ─────────────────────────────────────────
_observers: list = []


def on_language_change(callback) -> None:
    """Register a callable to be called whenever the language changes."""
    if callback not in _observers:
        _observers.append(callback)


def off_language_change(callback) -> None:
    """Unregister a callback (call this when a widget is destroyed)."""
    if callback in _observers:
        _observers.remove(callback)


def _notify_observers() -> None:
    dead = []
    for cb in list(_observers):
        try:
            cb()
        except Exception:
            dead.append(cb)
    for cb in dead:
        _observers.remove(cb)



# ── Active language (module-level, changed by set_language()) ─────────────────
_LANG: str = "en"


def set_language(code: str):
    """Set active language. code must be 'en', 'fr', or 'ar'."""
    global _LANG
    if code in ("en", "fr", "ar") and code != _LANG:
        _LANG = code
        _notify_observers()
    elif code in ("en", "fr", "ar"):
        _LANG = code


def get_language() -> str:
    return _LANG


def is_rtl() -> bool:
    """True when the active language is written right-to-left."""
    return _LANG == "ar"


def tr(key: str) -> str:
    """
    Return the translation of *key* in the active language.
    Falls back to the key itself if not found.
    """
    lang_dict = _TRANSLATIONS.get(_LANG, {})
    return lang_dict.get(key, _TRANSLATIONS["en"].get(key, key))


# ── Translation table ─────────────────────────────────────────────────────────
# Keys are English strings (canonical).  Add new strings here only.
_TRANSLATIONS: dict[str, dict[str, str]] = {

    # ── English (canonical) ───────────────────────────────────────────────────
    "en": {
        # General
        "Save":                         "💾  Save",
        "Cancel":                       "Cancel",
        "Close":                        "Close",
        "Refresh":                      "⟳  Refresh",
        "Edit":                         "✏  Edit",
        "Delete":                       "🗑",
        "Logout":                       "🚪  Logout",
        "Prev":                         "◀  Prev",
        "Next":                         "Next  ▶",
        "No image selected":            "No image selected",
        "Select Image":                 "📁  Select Image",
        "Reprint Barcode":              "🖨  Reprint Barcode",
        "Print barcode after saving":   "Print barcode label after saving",

        # Login
        "app_title":                    "SHOP MANAGER",
        "app_subtitle":                 "Clothing Commercial Manager",
        "USERNAME":                     "USERNAME",
        "PASSWORD":                     "PASSWORD",
        "Enter username":               "Enter username…",
        "Enter password":               "Enter password…",
        "LOGIN":                        "LOGIN  →",
        "Authenticating":               "Authenticating…",
        "version":                      "v2.0  •  Secure Access",
        "err_username_empty":           "⚠  Username cannot be empty.",
        "err_password_empty":           "⚠  Password cannot be empty.",
        "err_invalid_credentials":      "✕  Invalid username or password.",
        "err_db":                       "⚠  Database error: ",
        "welcome":                      "✔  Welcome, ",

        # Dashboard / Navigation
        "NAVIGATION":                   "NAVIGATION",
        "nav_dashboard":                "Dashboard",
        "nav_inventory":                "Inventory",
        "nav_sales":                    "Sales",
        "nav_history":                  "History",
        "nav_employees":                "Employees",
        "nav_settings":                 "Settings",
        "version_watermark":            "v2.0  •  Shop Manager",
        "Add Product":                  "➕  Add Product",

        # Home / HUD
        "TOTAL STOCK VALUE":            "TOTAL STOCK VALUE",
        "TODAY'S REVENUE":              "TODAY'S REVENUE",
        "ACTIVE ALERTS":                "ACTIVE ALERTS",
        "BARCODE SCAN":                 "🔍  BARCODE SCAN",
        "Scan or type barcode":         "Scan or type barcode…",
        "Press Enter to process sale":  "Press Enter to process sale",
        "welcome_body":                 "👋  Welcome to Shop Manager\n\nUse the sidebar to navigate.\nScan a barcode to process a quick sale.",

        # Inventory / Gallery
        "Inventory Management":         "📦  Inventory Management",
        "Search products":              "  Search products…",
        "No products yet":              "No products yet",
        "Add first product":            "Add your first product to see it here.",
        "No products found":            "No products found.",
        "OUT OF STOCK":                 "OUT OF STOCK",
        "All variations are sold out":  "All variations are sold out",
        "Out of Stock btn":             "🚫  Out of Stock",
        "Sell":                         "🛒  Sell",
        "No variations":                "No variations",

        # Quick Sell Popup
        "Select Variation":             "Select Variation",
        "Quantity to Sell":             "Quantity to Sell",
        "Confirm Sale":                 "✔  Confirm Sale",

        # Restock Popup
        "Confirm Restock":              "📦  Confirm Restock",
        "No variations found":          "No variations found for this product.",
        "Nothing to Restock":           "Nothing to Restock",
        "err_nothing_restock":          "Please enter a quantity for at least one variation.",
        "Restock Complete":             "Restock Complete ✔",

        # Add / Edit Product Window
        "Add New Product":              "➕  Add New Product",
        "Edit Product":                 "✏  Edit Product",
        "Update Product":               "💾  Update Product",
        "PRODUCT INFO":                 "PRODUCT INFO",
        "Product Name *":               "Product Name *",
        "Category *":                   "Category *",
        "Price (DA) *":                 "Price (DA) *",
        "Barcode":                      "Barcode",
        "VARIATIONS":                   "VARIATIONS  (Size · Color · Quantity)",
        "Size":                         "Size",
        "Color":                        "Color",
        "Qty":                          "Qty",
        "Add Variation":                "＋  Add Variation",
        "OPTIONS":                      "OPTIONS",
        "CURRENT BARCODE":              "CURRENT BARCODE",

        # History Page
        "Sales History":                "🕓  Sales History",
        "No sales found":               "No sales found for this period.",
        "Date & Time":                  "Date & Time",
        "Product":                      "Product",
        "Category":                     "Category",
        "Unit (DA)":                    "Unit (DA)",
        "Total (DA)":                   "Total (DA)",
        "TOTAL REVENUE":                "TOTAL REVENUE",
        "TOTAL PRODUCTS":           "TOTAL PRODUCTS",
        "UNITS SOLD":                   "UNITS SOLD",
        "BEST SELLER":                  "BEST SELLER",
        "AVG PER SALE":                 "AVG PER SALE",
        "Search history":               "  Search product, category, size, color…",

        # Employees Page
        "Employee Management":          "👥  Employee Management",
        "Add Employee":                 "＋  Add Employee",
        "Add New Employee":             "➕  Add New Employee",
        "Edit Employee":                "✏  Edit Employee",
        "No employees":                 "No employees found. Click  ＋ Add Employee  to create one.",
        "Username *":                   "Username *",
        "Role *":                       "Role *",
        "New Password":                 "New Password",
        "Confirm Password":             "Confirm Password",
        "err_username_req":             "⚠  Username is required.",
        "err_password_req":             "⚠  Password is required.",
        "err_passwords_no_match":       "⚠  Passwords do not match.",
        "err_password_short":           "⚠  Password must be at least 4 characters.",
        "Delete Employee":              "Delete Employee",
        "confirm_delete_employee":      "Delete account '{}'?\nThis cannot be undone.",

        # Settings Page
        "Settings":                     "⚙️  Settings",
        "Settings subtitle":            "Admin only  —  changes apply immediately",
        "SHOP INFO":                    "SHOP INFO",
        "shop_info_sub":                "Displayed in the title bar and printed documents",
        "Shop Name":                    "Shop Name",
        "Currency Symbol":              "Currency Symbol",
        "INVENTORY":                    "INVENTORY",
        "inventory_sub":                "Controls alerts and automatic history cleanup",
        "Low Stock Alert":              "Low Stock Alert (units)",
        "Keep Sales History":           "Keep Sales History (days)",
        "LANGUAGE":                     "LANGUAGE",
        "language_sub":                 "Interface language (restart required to apply)",
        "Interface Language":           "Interface Language",
        "SECURITY":                     "SECURITY",
        "security_sub":                 "Change your login password",
        "Current Password":             "Current Password",
        "New Password lbl":             "New Password",
        "Confirm New Password":         "Confirm New Password",
        "Change Password":              "🔒  Change Password",
        "err_old_pw_req":               "⚠  Current password is required.",
        "err_new_pw_req":               "⚠  New password is required.",
        "err_pw_short":                 "⚠  Password must be at least 4 characters.",
        "err_pw_mismatch":              "⚠  Passwords do not match.",
        "err_wrong_pw":                 "✕  Current password is incorrect.",
        "pw_changed_ok":                "✔  Password changed successfully.",
        "BACKUP":                       "BACKUP",
        "backup_sub":                   "Save a copy of the database to a safe location",
        "backup_desc":                  "Creates a full copy of  data/shop_manager.db  to any\nfolder you choose. Do this regularly!",
        "Backup Now":                   "💾  Backup Now",
        "DANGER ZONE":                  "DANGER ZONE",
        "danger_sub":                   "Irreversible actions — be careful",
        "Clear History":                "🗑  Clear All Sales History",
        "clear_history_desc":           "Clear all sales history from the database.\nThis cannot be undone.",
        "confirm_clear_history":        "This will permanently delete ALL sales records.\n\nAre you absolutely sure?",
        "Saved":                        "Saved",
        "shop_info_saved":              "Shop info updated successfully.",
        "inventory_saved":              "Inventory settings updated.",
        "language_saved":               "Language set to {}.\nRestart the app to apply.",
        "APPEARANCE":                   "APPEARANCE",
        "appearance_sub":               "Change the look of the app (applies immediately)",
        "App Theme":                    "App Theme",
        "Dark":                         "Dark",
        "Light":                        "Light",
        "System":                       "System",
        "history_cleared":              "All sales history has been cleared.",
        "Backup folder":                "Choose backup folder",
    },

    # ── French ────────────────────────────────────────────────────────────────
    "fr": {
        # General
        "Save":                         "💾  Enregistrer",
        "Cancel":                       "Annuler",
        "Close":                        "Fermer",
        "Refresh":                      "⟳  Actualiser",
        "Edit":                         "✏  Modifier",
        "Delete":                       "🗑",
        "Logout":                       "🚪  Déconnexion",
        "Prev":                         "◀  Préc.",
        "Next":                         "Suiv.  ▶",
        "No image selected":            "Aucune image sélectionnée",
        "Select Image":                 "📁  Choisir image",
        "Reprint Barcode":              "🖨  Réimprimer",
        "Print barcode after saving":   "Imprimer l'étiquette après sauvegarde",

        # Login
        "app_title":                    "GESTIONNAIRE",
        "app_subtitle":                 "Gestion Commerciale Vêtements",
        "USERNAME":                     "NOM D'UTILISATEUR",
        "PASSWORD":                     "MOT DE PASSE",
        "Enter username":               "Entrer le nom d'utilisateur…",
        "Enter password":               "Entrer le mot de passe…",
        "LOGIN":                        "CONNEXION  →",
        "Authenticating":               "Authentification…",
        "version":                      "v2.0  •  Accès Sécurisé",
        "err_username_empty":           "⚠  Le nom d'utilisateur est obligatoire.",
        "err_password_empty":           "⚠  Le mot de passe est obligatoire.",
        "err_invalid_credentials":      "✕  Nom d'utilisateur ou mot de passe incorrect.",
        "err_db":                       "⚠  Erreur base de données : ",
        "welcome":                      "✔  Bienvenue, ",

        # Dashboard / Navigation
        "NAVIGATION":                   "NAVIGATION",
        "nav_dashboard":                "Tableau de bord",
        "nav_inventory":                "Inventaire",
        "nav_sales":                    "Ventes",
        "nav_history":                  "Historique",
        "nav_employees":                "Employés",
        "nav_settings":                 "Paramètres",
        "version_watermark":            "v2.0  •  Gestionnaire",
        "Add Product":                  "➕  Ajouter produit",

        # Home / HUD
        "TOTAL STOCK VALUE":            "VALEUR DU STOCK",
        "TODAY'S REVENUE":              "CHIFFRE DU JOUR",
        "ACTIVE ALERTS":                "ALERTES ACTIVES",
        "BARCODE SCAN":                 "🔍  SCAN CODE-BARRES",
        "Scan or type barcode":         "Scanner ou saisir un code…",
        "Press Enter to process sale":  "Appuyer sur Entrée pour valider",
        "welcome_body":                 "👋  Bienvenue dans le Gestionnaire\n\nUtilisez la barre latérale pour naviguer.\nScannez un code-barres pour une vente rapide.",

        # Inventory / Gallery
        "Inventory Management":         "📦  Gestion des stocks",
        "Search products":              "  Rechercher des produits…",
        "No products yet":              "Aucun produit",
        "Add first product":            "Ajoutez votre premier produit ici.",
        "No products found":            "Aucun produit trouvé.",
        "OUT OF STOCK":                 "RUPTURE",
        "All variations are sold out":  "Toutes les variantes sont épuisées",
        "Out of Stock btn":             "🚫  Rupture de stock",
        "Sell":                         "🛒  Vendre",
        "No variations":                "Aucune variante",

        # Quick Sell Popup
        "Select Variation":             "Choisir la variante",
        "Quantity to Sell":             "Quantité à vendre",
        "Confirm Sale":                 "✔  Confirmer la vente",

        # Restock Popup
        "Confirm Restock":              "📦  Confirmer le réapprovisionnement",
        "No variations found":          "Aucune variante pour ce produit.",
        "Nothing to Restock":           "Rien à réapprovisionner",
        "err_nothing_restock":          "Veuillez saisir une quantité pour au moins une variante.",
        "Restock Complete":             "Réapprovisionnement terminé ✔",

        # Add / Edit Product
        "Add New Product":              "➕  Nouveau produit",
        "Edit Product":                 "✏  Modifier le produit",
        "Update Product":               "💾  Mettre à jour",
        "PRODUCT INFO":                 "INFORMATIONS PRODUIT",
        "Product Name *":               "Nom du produit *",
        "Category *":                   "Catégorie *",
        "Price (DA) *":                 "Prix (DA) *",
        "Barcode":                      "Code-barres",
        "VARIATIONS":                   "VARIANTES  (Taille · Couleur · Quantité)",
        "Size":                         "Taille",
        "Color":                        "Couleur",
        "Qty":                          "Qté",
        "Add Variation":                "＋  Ajouter variante",
        "OPTIONS":                      "OPTIONS",
        "CURRENT BARCODE":              "CODE-BARRES ACTUEL",

        # History Page
        "Sales History":                "🕓  Historique des ventes",
        "No sales found":               "Aucune vente sur cette période.",
        "Date & Time":                  "Date & Heure",
        "Product":                      "Produit",
        "Category":                     "Catégorie",
        "Unit (DA)":                    "PU (DA)",
        "Total (DA)":                   "Total (DA)",
        "TOTAL REVENUE":                "CHIFFRE D'AFFAIRES",
        "TOTAL PRODUCTS":           "TOTAL PRODUITS",
        "UNITS SOLD":                   "UNITÉS VENDUES",
        "BEST SELLER":                  "MEILLEURE VENTE",
        "AVG PER SALE":                 "PANIER MOYEN",
        "Search history":               "  Rechercher produit, catégorie, taille…",

        # Employees Page
        "Employee Management":          "👥  Gestion des employés",
        "Add Employee":                 "＋  Ajouter employé",
        "Add New Employee":             "➕  Nouvel employé",
        "Edit Employee":                "✏  Modifier employé",
        "No employees":                 "Aucun employé. Cliquez ＋ Ajouter employé.",
        "Username *":                   "Nom d'utilisateur *",
        "Role *":                       "Rôle *",
        "New Password":                 "Nouveau mot de passe",
        "Confirm Password":             "Confirmer le mot de passe",
        "err_username_req":             "⚠  Le nom d'utilisateur est requis.",
        "err_password_req":             "⚠  Le mot de passe est requis.",
        "err_passwords_no_match":       "⚠  Les mots de passe ne correspondent pas.",
        "err_password_short":           "⚠  Le mot de passe doit contenir au moins 4 caractères.",
        "Delete Employee":              "Supprimer l'employé",
        "confirm_delete_employee":      "Supprimer le compte '{}' ?\nCette action est irréversible.",

        # Settings Page
        "Settings":                     "⚙️  Paramètres",
        "Settings subtitle":            "Administrateur uniquement  —  modifications immédiates",
        "SHOP INFO":                    "INFOS BOUTIQUE",
        "shop_info_sub":                "Affiché dans la barre de titre et les documents",
        "Shop Name":                    "Nom de la boutique",
        "Currency Symbol":              "Symbole monétaire",
        "INVENTORY":                    "INVENTAIRE",
        "inventory_sub":                "Contrôle les alertes et le nettoyage automatique",
        "Low Stock Alert":              "Alerte stock bas (unités)",
        "Keep Sales History":           "Conserver l'historique (jours)",
        "LANGUAGE":                     "LANGUE",
        "language_sub":                 "Langue de l'interface (redémarrage requis)",
        "Interface Language":           "Langue de l'interface",
        "SECURITY":                     "SÉCURITÉ",
        "security_sub":                 "Modifier votre mot de passe",
        "Current Password":             "Mot de passe actuel",
        "New Password lbl":             "Nouveau mot de passe",
        "Confirm New Password":         "Confirmer le mot de passe",
        "Change Password":              "🔒  Changer le mot de passe",
        "err_old_pw_req":               "⚠  Le mot de passe actuel est requis.",
        "err_new_pw_req":               "⚠  Le nouveau mot de passe est requis.",
        "err_pw_short":                 "⚠  Minimum 4 caractères.",
        "err_pw_mismatch":              "⚠  Les mots de passe ne correspondent pas.",
        "err_wrong_pw":                 "✕  Mot de passe actuel incorrect.",
        "pw_changed_ok":                "✔  Mot de passe modifié avec succès.",
        "BACKUP":                       "SAUVEGARDE",
        "backup_sub":                   "Enregistrer une copie de la base de données",
        "backup_desc":                  "Crée une copie complète de shop_manager.db\ndans le dossier de votre choix. Faites-le régulièrement !",
        "Backup Now":                   "💾  Sauvegarder",
        "DANGER ZONE":                  "ZONE DANGEREUSE",
        "danger_sub":                   "Actions irréversibles — soyez prudent",
        "Clear History":                "🗑  Effacer tout l'historique",
        "clear_history_desc":           "Effacer tout l'historique des ventes.\nCette action est irréversible.",
        "confirm_clear_history":        "Tous les enregistrements de vente seront supprimés.\n\nÊtes-vous absolument sûr ?",
        "Saved":                        "Enregistré",
        "shop_info_saved":              "Informations boutique mises à jour.",
        "inventory_saved":              "Paramètres d'inventaire mis à jour.",
        "language_saved":               "Langue définie sur {}.\nRedémarrez l'application pour appliquer.",
        "APPEARANCE":                   "APPARENCE",
        "appearance_sub":               "Changer le thème de l'application (effet immédiat)",
        "App Theme":                    "Thème",
        "Dark":                         "Sombre",
        "Light":                        "Clair",
        "System":                       "Système",
        "history_cleared":              "Tout l'historique des ventes a été effacé.",
        "Backup folder":                "Choisir le dossier de sauvegarde",
    },

    # ── Arabic ────────────────────────────────────────────────────────────────
    "ar": {
        # General
        "Save":                         "💾  حفظ",
        "Cancel":                       "إلغاء",
        "Close":                        "إغلاق",
        "Refresh":                      "⟳  تحديث",
        "Edit":                         "✏  تعديل",
        "Delete":                       "🗑",
        "Logout":                       "🚪  تسجيل الخروج",
        "Prev":                         "◀  السابق",
        "Next":                         "التالي  ▶",
        "No image selected":            "لم يتم اختيار صورة",
        "Select Image":                 "📁  اختر صورة",
        "Reprint Barcode":              "🖨  إعادة طباعة",
        "Print barcode after saving":   "طباعة الباركود بعد الحفظ",

        # Login
        "app_title":                    "مدير المتجر",
        "app_subtitle":                 "إدارة تجارة الملابس",
        "USERNAME":                     "اسم المستخدم",
        "PASSWORD":                     "كلمة المرور",
        "Enter username":               "أدخل اسم المستخدم…",
        "Enter password":               "أدخل كلمة المرور…",
        "LOGIN":                        "دخول  ←",
        "Authenticating":               "جارٍ التحقق…",
        "version":                      "v2.0  •  دخول آمن",
        "err_username_empty":           "⚠  اسم المستخدم مطلوب.",
        "err_password_empty":           "⚠  كلمة المرور مطلوبة.",
        "err_invalid_credentials":      "✕  اسم المستخدم أو كلمة المرور غير صحيحة.",
        "err_db":                       "⚠  خطأ في قاعدة البيانات: ",
        "welcome":                      "✔  مرحباً، ",

        # Dashboard / Navigation
        "NAVIGATION":                   "القائمة",
        "nav_dashboard":                "لوحة التحكم",
        "nav_inventory":                "المخزون",
        "nav_sales":                    "المبيعات",
        "nav_history":                  "السجل",
        "nav_employees":                "الموظفون",
        "nav_settings":                 "الإعدادات",
        "version_watermark":            "v2.0  •  مدير المتجر",
        "Add Product":                  "➕  إضافة منتج",

        # Home / HUD
        "TOTAL STOCK VALUE":            "إجمالي قيمة المخزون",
        "TODAY'S REVENUE":              "إيرادات اليوم",
        "ACTIVE ALERTS":                "تنبيهات نشطة",
        "BARCODE SCAN":                 "🔍  مسح الباركود",
        "Scan or type barcode":         "امسح أو اكتب الباركود…",
        "Press Enter to process sale":  "اضغط Enter لتسجيل البيع",
        "welcome_body":                 "👋  مرحباً في مدير المتجر\n\nاستخدم الشريط الجانبي للتنقل.\nامسح الباركود لإجراء بيع سريع.",

        # Inventory / Gallery
        "Inventory Management":         "📦  إدارة المخزون",
        "Search products":              "  البحث عن منتج…",
        "No products yet":              "لا توجد منتجات",
        "Add first product":            "أضف منتجك الأول هنا.",
        "No products found":            "لم يتم العثور على منتجات.",
        "OUT OF STOCK":                 "نفذ المخزون",
        "All variations are sold out":  "جميع المتغيرات نفذت",
        "Out of Stock btn":             "🚫  نفذ المخزون",
        "Sell":                         "🛒  بيع",
        "No variations":                "لا توجد متغيرات",

        # Quick Sell Popup
        "Select Variation":             "اختر المتغير",
        "Quantity to Sell":             "الكمية المراد بيعها",
        "Confirm Sale":                 "✔  تأكيد البيع",

        # Restock Popup
        "Confirm Restock":              "📦  تأكيد التزويد",
        "No variations found":          "لا توجد متغيرات لهذا المنتج.",
        "Nothing to Restock":           "لا شيء للتزويد",
        "err_nothing_restock":          "يرجى إدخال كمية لمتغير واحد على الأقل.",
        "Restock Complete":             "اكتمل التزويد ✔",

        # Add / Edit Product
        "Add New Product":              "➕  إضافة منتج جديد",
        "Edit Product":                 "✏  تعديل المنتج",
        "Update Product":               "💾  تحديث المنتج",
        "PRODUCT INFO":                 "معلومات المنتج",
        "Product Name *":               "اسم المنتج *",
        "Category *":                   "الفئة *",
        "Price (DA) *":                 "السعر (دج) *",
        "Barcode":                      "الباركود",
        "VARIATIONS":                   "المتغيرات  (المقاس · اللون · الكمية)",
        "Size":                         "المقاس",
        "Color":                        "اللون",
        "Qty":                          "الكمية",
        "Add Variation":                "＋  إضافة متغير",
        "OPTIONS":                      "الخيارات",
        "CURRENT BARCODE":              "الباركود الحالي",

        # History Page
        "Sales History":                "🕓  سجل المبيعات",
        "No sales found":               "لا توجد مبيعات في هذه الفترة.",
        "Date & Time":                  "التاريخ والوقت",
        "Product":                      "المنتج",
        "Category":                     "الفئة",
        "Unit (DA)":                    "سعر الوحدة",
        "Total (DA)":                   "الإجمالي",
        "TOTAL REVENUE":                "إجمالي الإيرادات",
        "TOTAL PRODUCTS":           "إجمالي المنتجات",
        "UNITS SOLD":                   "الوحدات المباعة",
        "BEST SELLER":                  "الأكثر مبيعاً",
        "AVG PER SALE":                 "متوسط البيع",
        "Search history":               "  البحث في المنتج، الفئة، المقاس…",

        # Employees Page
        "Employee Management":          "👥  إدارة الموظفين",
        "Add Employee":                 "＋  إضافة موظف",
        "Add New Employee":             "➕  موظف جديد",
        "Edit Employee":                "✏  تعديل موظف",
        "No employees":                 "لا يوجد موظفون. انقر على ＋ إضافة موظف.",
        "Username *":                   "اسم المستخدم *",
        "Role *":                       "الدور *",
        "New Password":                 "كلمة مرور جديدة",
        "Confirm Password":             "تأكيد كلمة المرور",
        "err_username_req":             "⚠  اسم المستخدم مطلوب.",
        "err_password_req":             "⚠  كلمة المرور مطلوبة.",
        "err_passwords_no_match":       "⚠  كلمتا المرور غير متطابقتين.",
        "err_password_short":           "⚠  كلمة المرور يجب أن تحتوي على 4 أحرف على الأقل.",
        "Delete Employee":              "حذف الموظف",
        "confirm_delete_employee":      "هل تريد حذف الحساب '{}' ؟\nلا يمكن التراجع عن هذا الإجراء.",

        # Settings Page
        "Settings":                     "⚙️  الإعدادات",
        "Settings subtitle":            "للمدير فقط  —  التغييرات تُطبَّق فوراً",
        "SHOP INFO":                    "معلومات المتجر",
        "shop_info_sub":                "يظهر في شريط العنوان والمستندات المطبوعة",
        "Shop Name":                    "اسم المتجر",
        "Currency Symbol":              "رمز العملة",
        "INVENTORY":                    "المخزون",
        "inventory_sub":                "يتحكم في التنبيهات والتنظيف التلقائي",
        "Low Stock Alert":              "تنبيه المخزون المنخفض (وحدات)",
        "Keep Sales History":           "الاحتفاظ بسجل المبيعات (أيام)",
        "LANGUAGE":                     "اللغة",
        "language_sub":                 "لغة الواجهة (يلزم إعادة التشغيل)",
        "Interface Language":           "لغة الواجهة",
        "SECURITY":                     "الأمان",
        "security_sub":                 "تغيير كلمة مرور الدخول",
        "Current Password":             "كلمة المرور الحالية",
        "New Password lbl":             "كلمة مرور جديدة",
        "Confirm New Password":         "تأكيد كلمة المرور",
        "Change Password":              "🔒  تغيير كلمة المرور",
        "err_old_pw_req":               "⚠  كلمة المرور الحالية مطلوبة.",
        "err_new_pw_req":               "⚠  كلمة المرور الجديدة مطلوبة.",
        "err_pw_short":                 "⚠  يجب أن تحتوي على 4 أحرف على الأقل.",
        "err_pw_mismatch":              "⚠  كلمتا المرور غير متطابقتين.",
        "err_wrong_pw":                 "✕  كلمة المرور الحالية غير صحيحة.",
        "pw_changed_ok":                "✔  تم تغيير كلمة المرور بنجاح.",
        "BACKUP":                       "النسخ الاحتياطي",
        "backup_sub":                   "حفظ نسخة من قاعدة البيانات في مكان آمن",
        "backup_desc":                  "ينشئ نسخة كاملة من shop_manager.db\nفي المجلد الذي تختاره. افعل ذلك بانتظام!",
        "Backup Now":                   "💾  نسخ احتياطي الآن",
        "DANGER ZONE":                  "منطقة الخطر",
        "danger_sub":                   "إجراءات لا يمكن التراجع عنها — كن حذراً",
        "Clear History":                "🗑  مسح سجل المبيعات",
        "clear_history_desc":           "مسح كامل سجل المبيعات من قاعدة البيانات.\nلا يمكن التراجع عن هذا الإجراء.",
        "confirm_clear_history":        "سيتم حذف جميع سجلات المبيعات نهائياً.\n\nهل أنت متأكد تماماً؟",
        "Saved":                        "تم الحفظ",
        "shop_info_saved":              "تم تحديث معلومات المتجر.",
        "inventory_saved":              "تم تحديث إعدادات المخزون.",
        "language_saved":               "تم تعيين اللغة إلى {}.\nأعد تشغيل التطبيق للتطبيق.",
        "APPEARANCE":                   "المظهر",
        "appearance_sub":               "تغيير مظهر التطبيق (يُطبَّق فوراً)",
        "App Theme":                    "سمة التطبيق",
        "Dark":                         "داكن",
        "Light":                        "فاتح",
        "System":                       "النظام",
        "history_cleared":              "تم مسح كامل سجل المبيعات.",
        "Backup folder":                "اختر مجلد النسخ الاحتياطي",
    },
}