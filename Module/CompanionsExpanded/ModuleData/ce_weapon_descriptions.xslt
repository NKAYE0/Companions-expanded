<?xml version="1.0" encoding="utf-8"?>
<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform">
	<xsl:output omit-xml-declaration="yes" />
	<xsl:template match="@*|node()">
		<xsl:copy>
			<xsl:apply-templates select="@*|node()" />
		</xsl:copy>
	</xsl:template>
	<!-- Lets the sword be used in one hand or two. -->
	<xsl:template match="WeaponDescription[@id='TwoHandedSword' or @id='OneHandedBastardSword' or @id='OneHandedBastardSwordAlternative']/AvailablePieces">
		<xsl:copy>
			<xsl:apply-templates select="@*|node()" />
			<AvailablePiece id="ce_reforged_blade_blade" />
			<AvailablePiece id="ce_reforged_blade_guard" />
			<AvailablePiece id="ce_reforged_blade_grip" />
			<AvailablePiece id="ce_reforged_blade_pommel" />
		</xsl:copy>
	</xsl:template>
	<!-- Lets Wit and Billy's Blade be used in one hand. -->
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
		</xsl:copy>
	</xsl:template>
</xsl:stylesheet>
