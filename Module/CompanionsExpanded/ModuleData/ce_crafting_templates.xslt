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
		</xsl:copy>
	</xsl:template>
	<!-- Adds Wit's parts to the one-handed sword design. -->
	<xsl:template match="CraftingTemplate[@id='OneHandedSword']/UsablePieces">
		<xsl:copy>
			<xsl:apply-templates select="@*|node()" />
			<UsablePiece piece_id="ce_wit_blade" />
			<UsablePiece piece_id="ce_wit_guard" />
			<UsablePiece piece_id="ce_wit_grip" />
			<UsablePiece piece_id="ce_wit_pommel" />
		</xsl:copy>
	</xsl:template>
</xsl:stylesheet>
