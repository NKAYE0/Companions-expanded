<?xml version="1.0" encoding="utf-8"?>
<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform">
	<xsl:output omit-xml-declaration="yes" />
	<xsl:template match="@*|node()">
		<xsl:copy>
			<xsl:apply-templates select="@*|node()" />
		</xsl:copy>
	</xsl:template>
	<!-- Lets these swords be used in two hands. -->
	<xsl:template match="WeaponDescription[@id='TwoHandedSword']/AvailablePieces">
		<xsl:copy>
			<xsl:apply-templates select="@*|node()" />
			<AvailablePiece id="ce_reforged_blade_blade" />
			<AvailablePiece id="ce_reforged_blade_guard" />
			<AvailablePiece id="ce_reforged_blade_grip" />
			<AvailablePiece id="ce_reforged_blade_pommel" />
			<AvailablePiece id="ce_dragon_slayer_blade" />
			<AvailablePiece id="ce_dragon_slayer_guard" />
			<AvailablePiece id="ce_dragon_slayer_grip" />
			<AvailablePiece id="ce_dragon_slayer_pommel" />
		</xsl:copy>
	</xsl:template>
	<!-- Lets the Reforged Blade be used in one hand too. -->
	<xsl:template match="WeaponDescription[@id='OneHandedBastardSword' or @id='OneHandedBastardSwordAlternative']/AvailablePieces">
		<xsl:copy>
			<xsl:apply-templates select="@*|node()" />
			<AvailablePiece id="ce_reforged_blade_blade" />
			<AvailablePiece id="ce_reforged_blade_guard" />
			<AvailablePiece id="ce_reforged_blade_grip" />
			<AvailablePiece id="ce_reforged_blade_pommel" />
		</xsl:copy>
	</xsl:template>
	<!-- Lets these swords be used in one hand. -->
	<xsl:template match="WeaponDescription[@id='OneHandedSword']/AvailablePieces">
		<xsl:copy>
			<xsl:apply-templates select="@*|node()" />
			<AvailablePiece id="ce_wit_blade" />
			<AvailablePiece id="ce_wit_guard" />
			<AvailablePiece id="ce_wit_grip" />
			<AvailablePiece id="ce_wit_pommel" />
			<AvailablePiece id="ce_billys_blade_blade" />
			<AvailablePiece id="ce_billys_blade_guard" />
			<AvailablePiece id="ce_billys_blade_grip" />
			<AvailablePiece id="ce_billys_blade_pommel" />
			<AvailablePiece id="ce_ananyzapata_blade" />
			<AvailablePiece id="ce_ananyzapata_guard" />
			<AvailablePiece id="ce_ananyzapata_grip" />
			<AvailablePiece id="ce_ananyzapata_pommel" />
			<AvailablePiece id="ce_valyrian_arakh_blade" />
			<AvailablePiece id="ce_valyrian_arakh_handle" />
			<AvailablePiece id="ce_afrar_tachi_blade" />
			<AvailablePiece id="ce_afrar_tachi_handle" />
			<AvailablePiece id="ce_red_death_blade" />
			<AvailablePiece id="ce_red_death_handle" />
			<AvailablePiece id="ce_moon_tide_blade" />
			<AvailablePiece id="ce_moon_tide_handle" />
			<AvailablePiece id="ce_sultans_wrath_blade" />
			<AvailablePiece id="ce_sultans_wrath_handle" />
			<AvailablePiece id="ce_trunks_sword_blade" />
			<AvailablePiece id="ce_trunks_sword_handle" />
			<AvailablePiece id="ce_sword_of_kings_blade" />
			<AvailablePiece id="ce_sword_of_kings_handle" />
			<AvailablePiece id="ce_joji_katana_blade" />
			<AvailablePiece id="ce_joji_katana_handle" />
			<AvailablePiece id="ce_old_katana_blade" />
			<AvailablePiece id="ce_old_katana_handle" />
			<AvailablePiece id="ce_serenno_blade_blade" />
			<AvailablePiece id="ce_serenno_blade_handle" />
		</xsl:copy>
	</xsl:template>
	<!-- Lets this axe be used in two hands. -->
	<xsl:template match="WeaponDescription[@id='TwoHandedAxe']/AvailablePieces">
		<xsl:copy>
			<xsl:apply-templates select="@*|node()" />
			<AvailablePiece id="ce_gomli_axe_head" />
			<AvailablePiece id="ce_ragnar_axe_head" />
			<AvailablePiece id="ce_ragnar_axe_handle" />
			<AvailablePiece id="ce_gomli_axe_handle" />
		</xsl:copy>
	</xsl:template>
	<!-- Lets this axe be used in one hand. -->
	<xsl:template match="WeaponDescription[@id='OneHandedAxe']/AvailablePieces">
		<xsl:copy>
			<xsl:apply-templates select="@*|node()" />
			<AvailablePiece id="ce_ashen_axe_head" />
			<AvailablePiece id="ce_ashen_axe_handle" />
		</xsl:copy>
	</xsl:template>
	<!-- Lets the trident be used in one hand, in two hands, couched and braced. -->
	<xsl:template match="WeaponDescription[@id='OneHandedPolearm' or @id='TwoHandedPolearm' or @id='TwoHandedPolearm_Couchable' or @id='TwoHandedPolearm_Bracing']/AvailablePieces">
		<xsl:copy>
			<xsl:apply-templates select="@*|node()" />
			<AvailablePiece id="ce_trident_head" />
			<AvailablePiece id="ce_trident_handle" />
		</xsl:copy>
	</xsl:template>
	<!-- Lets this hammer be used in one hand. -->
	<xsl:template match="WeaponDescription[@id='Mace']/AvailablePieces">
		<xsl:copy>
			<xsl:apply-templates select="@*|node()" />
			<AvailablePiece id="ce_mjolnir_head" />
			<AvailablePiece id="ce_mjolnir_handle" />
		</xsl:copy>
	</xsl:template>
</xsl:stylesheet>
