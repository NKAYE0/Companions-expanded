<?xml version="1.0" encoding="utf-8"?>
<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform">
	<xsl:output omit-xml-declaration="yes" />
	<xsl:template match="@*|node()">
		<xsl:copy>
			<xsl:apply-templates select="@*|node()" />
		</xsl:copy>
	</xsl:template>
	<!-- Adds the parts to the two-handed sword design. -->
	<xsl:template match="CraftingTemplate[@id='TwoHandedSword']/UsablePieces">
		<xsl:copy>
			<xsl:apply-templates select="@*|node()" />
			<UsablePiece piece_id="ce_reforged_blade_blade" />
			<UsablePiece piece_id="ce_reforged_blade_guard" />
			<UsablePiece piece_id="ce_reforged_blade_grip" />
			<UsablePiece piece_id="ce_reforged_blade_pommel" />
			<UsablePiece piece_id="ce_dragon_slayer_blade" />
			<UsablePiece piece_id="ce_dragon_slayer_guard" />
			<UsablePiece piece_id="ce_dragon_slayer_grip" />
			<UsablePiece piece_id="ce_dragon_slayer_pommel" />
		</xsl:copy>
	</xsl:template>
	<!-- Adds the parts to the one-handed sword design. -->
	<xsl:template match="CraftingTemplate[@id='OneHandedSword']/UsablePieces">
		<xsl:copy>
			<xsl:apply-templates select="@*|node()" />
			<UsablePiece piece_id="ce_wit_blade" />
			<UsablePiece piece_id="ce_wit_guard" />
			<UsablePiece piece_id="ce_wit_grip" />
			<UsablePiece piece_id="ce_wit_pommel" />
			<UsablePiece piece_id="ce_billys_blade_blade" />
			<UsablePiece piece_id="ce_billys_blade_guard" />
			<UsablePiece piece_id="ce_billys_blade_grip" />
			<UsablePiece piece_id="ce_billys_blade_pommel" />
			<UsablePiece piece_id="ce_ananyzapata_blade" />
			<UsablePiece piece_id="ce_ananyzapata_guard" />
			<UsablePiece piece_id="ce_ananyzapata_grip" />
			<UsablePiece piece_id="ce_ananyzapata_pommel" />
			<UsablePiece piece_id="ce_valyrian_arakh_blade" />
			<UsablePiece piece_id="ce_valyrian_arakh_handle" />
			<UsablePiece piece_id="ce_afrar_tachi_blade" />
			<UsablePiece piece_id="ce_afrar_tachi_handle" />
			<UsablePiece piece_id="ce_red_death_blade" />
			<UsablePiece piece_id="ce_red_death_handle" />
			<UsablePiece piece_id="ce_moon_tide_blade" />
			<UsablePiece piece_id="ce_moon_tide_handle" />
			<UsablePiece piece_id="ce_sultans_wrath_blade" />
			<UsablePiece piece_id="ce_sultans_wrath_handle" />
			<UsablePiece piece_id="ce_trunks_sword_blade" />
			<UsablePiece piece_id="ce_trunks_sword_handle" />
			<UsablePiece piece_id="ce_sword_of_kings_blade" />
			<UsablePiece piece_id="ce_sword_of_kings_handle" />
			<UsablePiece piece_id="ce_joji_katana_blade" />
			<UsablePiece piece_id="ce_joji_katana_handle" />
			<UsablePiece piece_id="ce_old_katana_blade" />
			<UsablePiece piece_id="ce_old_katana_handle" />
			<UsablePiece piece_id="ce_serenno_blade_blade" />
			<UsablePiece piece_id="ce_serenno_blade_handle" />
		</xsl:copy>
	</xsl:template>
	<!-- Adds the parts to the two-handed axe design. -->
	<xsl:template match="CraftingTemplate[@id='TwoHandedAxe']/UsablePieces">
		<xsl:copy>
			<xsl:apply-templates select="@*|node()" />
			<UsablePiece piece_id="ce_gomli_axe_head" />
			<UsablePiece piece_id="ce_ragnar_axe_head" />
			<UsablePiece piece_id="ce_ragnar_axe_handle" />
			<UsablePiece piece_id="ce_gomli_axe_handle" />
		</xsl:copy>
	</xsl:template>
	<!-- Adds the parts to the one-handed axe design. -->
	<xsl:template match="CraftingTemplate[@id='OneHandedAxe']/UsablePieces">
		<xsl:copy>
			<xsl:apply-templates select="@*|node()" />
			<UsablePiece piece_id="ce_ashen_axe_head" />
			<UsablePiece piece_id="ce_ashen_axe_handle" />
		</xsl:copy>
	</xsl:template>
	<!-- Adds the parts to the spear design. -->
	<xsl:template match="CraftingTemplate[@id='TwoHandedPolearm']/UsablePieces">
		<xsl:copy>
			<xsl:apply-templates select="@*|node()" />
			<UsablePiece piece_id="ce_trident_head" />
			<UsablePiece piece_id="ce_trident_handle" />
		</xsl:copy>
	</xsl:template>
	<!-- Adds the parts to the mace design. -->
	<xsl:template match="CraftingTemplate[@id='Mace']/UsablePieces">
		<xsl:copy>
			<xsl:apply-templates select="@*|node()" />
			<UsablePiece piece_id="ce_mjolnir_head" />
			<UsablePiece piece_id="ce_mjolnir_handle" />
		</xsl:copy>
	</xsl:template>
</xsl:stylesheet>
