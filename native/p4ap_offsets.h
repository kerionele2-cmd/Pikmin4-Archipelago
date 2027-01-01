#ifndef P4AP_OFFSETS_H
#define P4AP_OFFSETS_H

/* Executable and global offsets in Pikmin 4's main NSO.
 * Pass -DP4AP_GAME_201 when compiling against Pikmin 4 v2.0.1 (Pluckomp 0.4.2/0.4.3).
 * Default targets Pikmin 4 v2.0.0 (Pluckomp 0.4.0/0.4.1). */

#ifdef P4AP_GAME_201

#define P4_PC_TICK               0x58cdba0u
#define P4_SAVE_ROOT             0x93c8038u
#define P4_GIVE_TREASURE         0x1f03710u
#define P4_GIVE_CREATURE         0x1f047a0u
#define P4_GIVE_RESCUE           0x1f03d50u
#define P4_CHECK_TEXT            0x82179aau
#define P4_MENU_NAMES            0x7fbf8c0u
#define P4_TEXT_SET              0x2d5eb00u
#define P4_TEXT_SET_ALT          0x2d62840u
#define P4_TEXT_FROM_STRING      0x367dff0u
#define P4_GMALLOC               0x989d340u
#define P4_FNAME_POOL            0x98ba640u
#define P4_GAMEPLAY_MGR          0x93cebc8u
#define P4_GENSEI_NAME           0x93ba578u
#define P4_FLOW_TOK_A            0x93cf4d0u
#define P4_FLOW_TOK_B            0x93cf4f0u
#define P4_ADD_SPARKLIUM         0x1ca96a0u
#define P4_ADD_OTAKARA_SPARKLIUM 0x1cabed0u
#define P4_SPARK_INC             0x1cab1b0u
#define P4_SPARK_MGR_ROOT        0x93be090u
#define P4_GET_HAPPY_OWNER       0x0d9a2d0u
#define P4_HAPPY_APPLY_GROW      0x142c350u
#define P4_ADD_PIECES            0x212acd0u
#define P4_ADD_PIECES_NOTIFY     0x1caa230u
#define P4_GET_BAG_ITEM          0x212d560u
#define P4_SET_BAG_ITEM          0x212d540u
#define P4_RESCUE_ELEM           0x215c8c0u
#define P4_TITLE_FLOW            0x1f5a750u
#define P4_TITLE_LAYOUT          0x4c79400u
#define P4_TITLE_PRESENTER_VT    0x8b17d98u
#define P4_TITLE_WIDGET_VT       0x8b73610u
#define P4_AREA_SELECT_OPEN      0x240d170u
#define P4_AREA_SELECT_FOCUS     0x2413390u
#define P4_AREA_SELECT_INPUT     0x28cf1b0u
#define P4_AREA_CTRL_CALL        0x28c4f60u
#define P4_AREA_SET_ROW_ICON     0x241c050u
#define P4_AREA_ROW_APPLY_ICON   0x22031a0u
#define P4_AREA_STOP_ALL_ANIMS   0x4cefc70u
#define P4_AREA_GET_ROW          0x22beec0u
#define P4_AREA_ROW_SET_NEW      0x2203640u
#define P4_AREA_ROW_SET_NAME     0x22027a0u
#define P4_AREA_ROW_SET_HINT_A   0x2202c70u
#define P4_AREA_ROW_SET_HINT_B   0x2202ad0u
#define P4_AREA_GUOBJ_CHUNKS     0x98d45f0u
#define P4_AREA_GUOBJ_COUNT      0x98d4604u
#define P4_AREA_TABLE_PTR        0x93f3e58u
#define P4_AREA_TABLE_COUNT      0x93f3e60u

#else /* Pikmin 4 v2.0.0 (Pluckomp 0.4.0/0.4.1) */

#define P4_PC_TICK               0x58ce2b0u
#define P4_SAVE_ROOT             0x93cb038u
#define P4_GIVE_TREASURE         0x1f03570u
#define P4_GIVE_CREATURE         0x1f04600u
#define P4_GIVE_RESCUE           0x1f03bb0u
#define P4_CHECK_TEXT            0x8218d6au
#define P4_MENU_NAMES            0x7fc0cc0u
#define P4_TEXT_SET              0x2d5f210u
#define P4_TEXT_SET_ALT          0x2d62f50u
#define P4_TEXT_FROM_STRING      0x367e700u
#define P4_GMALLOC               0x98a0340u
#define P4_FNAME_POOL            0x98bd640u
#define P4_GAMEPLAY_MGR          0x93d1bc8u
#define P4_GENSEI_NAME           0x93bd578u
#define P4_FLOW_TOK_A            0x93d24d0u
#define P4_FLOW_TOK_B            0x93d24f0u
#define P4_ADD_SPARKLIUM         0x1ca96e0u
#define P4_ADD_OTAKARA_SPARKLIUM 0x1cabf10u
#define P4_SPARK_INC             0x1cab1f0u
#define P4_SPARK_MGR_ROOT        0x93c1090u
#define P4_GET_HAPPY_OWNER       0x0d9a2d0u
#define P4_HAPPY_APPLY_GROW      0x142c330u
#define P4_ADD_PIECES            0x212af00u
#define P4_ADD_PIECES_NOTIFY     0x1caa270u
#define P4_GET_BAG_ITEM          0x212d790u
#define P4_SET_BAG_ITEM          0x212d770u
#define P4_RESCUE_ELEM           0x215caf0u
#define P4_TITLE_FLOW            0x1f5a5b0u
#define P4_TITLE_LAYOUT          0x4c79b10u
#define P4_TITLE_PRESENTER_VT    0x8b19e00u
#define P4_TITLE_WIDGET_VT       0x8b75678u
#define P4_AREA_SELECT_OPEN      0x240d480u
#define P4_AREA_SELECT_FOCUS     0x24136a0u
#define P4_AREA_SELECT_INPUT     0x28cf8c0u
#define P4_AREA_CTRL_CALL        0x28c5670u
#define P4_AREA_SET_ROW_ICON     0x241c360u
#define P4_AREA_ROW_APPLY_ICON   0x2203440u
#define P4_AREA_STOP_ALL_ANIMS   0x4cf0380u
#define P4_AREA_GET_ROW          0x22bf160u
#define P4_AREA_ROW_SET_NEW      0x22038e0u
#define P4_AREA_ROW_SET_NAME     0x2202a40u
#define P4_AREA_ROW_SET_HINT_A   0x2202f10u
#define P4_AREA_ROW_SET_HINT_B   0x2202d70u
#define P4_AREA_GUOBJ_CHUNKS     0x98d75f0u
#define P4_AREA_GUOBJ_COUNT      0x98d7604u
#define P4_AREA_TABLE_PTR        0x93f6e58u
#define P4_AREA_TABLE_COUNT      0x93f6e60u

#endif

#endif /* P4AP_OFFSETS_H */
