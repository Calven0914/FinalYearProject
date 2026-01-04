from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak, Image
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from datetime import datetime
import json
import os
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend
import numpy as np
import tempfile

class ReportGenerator:
    def __init__(self, video, analytics, output_path):
        self.video = video
        self.analytics = analytics
        self.output_path = output_path
        self.doc = SimpleDocTemplate(output_path, pagesize=A4)
        self.styles = getSampleStyleSheet()
        self.story = []
        self.temp_images = []  # Track temporary image files
        
    def generate(self):
        """Generate complete PDF report"""
        self._add_title()
        self._add_video_info()
        self._add_summary_statistics()
        self._add_charts()
        self._add_zone_occupation()
        self._add_detailed_analytics()
        self._add_recommendations()
        
        # Build PDF
        self.doc.build(self.story)
        
        # Clean up temporary images
        self._cleanup_temp_images()
        
        return self.output_path
    
    def _cleanup_temp_images(self):
        """Delete temporary chart images"""
        for img_path in self.temp_images:
            try:
                if os.path.exists(img_path):
                    os.remove(img_path)
            except:
                pass
    
    def _add_title(self):
        """Add report title and header"""
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1a1a1a'),
            spaceAfter=30,
            alignment=TA_CENTER
        )
        
        title = Paragraph("Café Analytics Report", title_style)
        self.story.append(title)
        
        subtitle = Paragraph(
            f"Generated on {datetime.now().strftime('%B %d, %Y at %H:%M')}",
            self.styles['Normal']
        )
        self.story.append(subtitle)
        self.story.append(Spacer(1, 0.3*inch))
    
    def _add_video_info(self):
        """Add video information section"""
        heading = Paragraph("Video Information", self.styles['Heading2'])
        self.story.append(heading)
        self.story.append(Spacer(1, 0.2*inch))
        
        video_data = [
            ['Video Name:', self.video.original_filename],
            ['Upload Date:', self.video.upload_date.strftime('%Y-%m-%d %H:%M')],
            ['Duration:', f"{self.video.duration:.2f} seconds" if self.video.duration else "N/A"],
            ['Processing Status:', self.video.status.capitalize()]
        ]
        
        table = Table(video_data, colWidths=[2*inch, 4*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f0f0f0')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey)
        ]))
        
        self.story.append(table)
        self.story.append(Spacer(1, 0.4*inch))
    
    def _add_summary_statistics(self):
        """Add summary statistics section"""
        heading = Paragraph("Summary Statistics", self.styles['Heading2'])
        self.story.append(heading)
        self.story.append(Spacer(1, 0.2*inch))
        
        summary_data = [
            ['Metric', 'Value'],
            ['Total Customers Detected', str(self.analytics.total_customers or 0)],
            ['Average Dwell Time', f"{self.analytics.avg_dwell_time:.2f} minutes" if self.analytics.avg_dwell_time else "N/A"],
            ['Peak Hours', self.analytics.peak_hours or "N/A"]
        ]
        
        table = Table(summary_data, colWidths=[3*inch, 3*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4472C4')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 11),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        self.story.append(table)
        self.story.append(Spacer(1, 0.4*inch))
    
    def _add_charts(self):
        """Add visual charts"""
        heading = Paragraph("Visual Analytics", self.styles['Heading2'])
        self.story.append(heading)
        self.story.append(Spacer(1, 0.2*inch))
        
        # Generate daily distribution chart
        if self.analytics.daily_distribution:
            try:
                daily_data = json.loads(self.analytics.daily_distribution)
                
                if daily_data:
                    chart_path = self._generate_bar_chart(daily_data)
                    if chart_path:
                        img = Image(chart_path, width=5*inch, height=3*inch)
                        self.story.append(img)
                        self.story.append(Spacer(1, 0.2*inch))
            except:
                pass
        
        self.story.append(Spacer(1, 0.3*inch))
    
    def _generate_bar_chart(self, data):
        """Generate bar chart image"""
        try:
            fig, ax = plt.subplots(figsize=(8, 5))
            
            times = list(data.keys())
            counts = list(data.values())
            
            bars = ax.bar(times, counts, color='#4472C4', alpha=0.7)
            ax.set_xlabel('Time of Day', fontsize=12)
            ax.set_ylabel('Customer Count', fontsize=12)
            ax.set_title('Daily Activity Distribution', fontsize=14, fontweight='bold')
            ax.grid(axis='y', alpha=0.3)
            
            # Rotate x-axis labels if too many
            if len(times) > 10:
                plt.xticks(rotation=45, ha='right')
            
            plt.tight_layout()
            
            # Save to temporary file
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.png')
            plt.savefig(temp_file.name, dpi=150, bbox_inches='tight')
            plt.close(fig)
            
            self.temp_images.append(temp_file.name)
            return temp_file.name
        except Exception as e:
            print(f"Error generating bar chart: {e}")
            return None
    
    def _add_zone_occupation(self):
        """Add zone occupation section"""
        heading = Paragraph("Zone Occupation Analysis", self.styles['Heading2'])
        self.story.append(heading)
        self.story.append(Spacer(1, 0.2*inch))
        
        if self.analytics.zone_occupation:
            try:
                zone_data = json.loads(self.analytics.zone_occupation)
                
                # Generate zone heatmap visualization
                chart_path = self._generate_zone_heatmap(zone_data)
                if chart_path:
                    img = Image(chart_path, width=4*inch, height=4*inch)
                    self.story.append(img)
                    self.story.append(Spacer(1, 0.2*inch))
                
                # Create zone occupation table
                table_data = [['Zone', 'Occupation Time (minutes)']]
                zones_sorted = sorted(zone_data.items())
                for zone, time in zones_sorted:
                    table_data.append([f"Zone {zone}", f"{time:.2f}"])
                
                table = Table(table_data, colWidths=[1.5*inch, 2.5*inch])
                table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#70AD47')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, -1), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
                ]))
                
                self.story.append(table)
            except Exception as e:
                print(f"Error adding zone occupation: {e}")
        else:
            self.story.append(Paragraph("No zone occupation data available.", self.styles['Normal']))
        
        self.story.append(Spacer(1, 0.4*inch))
    
    def _generate_zone_heatmap(self, zone_data):
        """Generate zone heatmap visualization"""
        try:
            fig, ax = plt.subplots(figsize=(6, 6))
            
            # Create 3x3 grid
            zones = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I']
            grid = np.zeros((3, 3))
            
            for i, zone in enumerate(zones):
                row = i // 3
                col = i % 3
                grid[row, col] = zone_data.get(zone, 0)
            
            # Create heatmap
            im = ax.imshow(grid, cmap='YlOrRd', aspect='auto')
            
            # Add zone labels
            for i in range(3):
                for j in range(3):
                    zone_idx = i * 3 + j
                    zone_label = zones[zone_idx]
                    time_val = grid[i, j]
                    
                    text = ax.text(j, i, f'{zone_label}\n{time_val:.1f} min',
                                 ha="center", va="center", color="black", fontsize=12, fontweight='bold')
            
            ax.set_xticks([])
            ax.set_yticks([])
            ax.set_title('Zone Occupation Heatmap\n(3x3 Grid Layout)', fontsize=14, fontweight='bold')
            
            # Add colorbar
            cbar = plt.colorbar(im, ax=ax)
            cbar.set_label('Occupation Time (minutes)', rotation=270, labelpad=20)
            
            plt.tight_layout()
            
            # Save to temporary file
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.png')
            plt.savefig(temp_file.name, dpi=150, bbox_inches='tight')
            plt.close(fig)
            
            self.temp_images.append(temp_file.name)
            return temp_file.name
        except Exception as e:
            print(f"Error generating zone heatmap: {e}")
            return None
    
    def _add_detailed_analytics(self):
        """Add detailed analytics section"""
        heading = Paragraph("Detailed Activity Distribution", self.styles['Heading2'])
        self.story.append(heading)
        self.story.append(Spacer(1, 0.2*inch))
        
        # Parse daily distribution
        if self.analytics.daily_distribution:
            try:
                daily_data = json.loads(self.analytics.daily_distribution)
                
                if daily_data:
                    # Create table data
                    table_data = [['Time Period', 'Customer Count']]
                    for time_period, count in sorted(daily_data.items()):
                        table_data.append([time_period, str(count)])
                    
                    table = Table(table_data, colWidths=[3*inch, 3*inch])
                    table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#70AD47')),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('FONTSIZE', (0, 0), (-1, -1), 10),
                        ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
                        ('GRID', (0, 0), (-1, -1), 1, colors.black),
                        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
                    ]))
                    
                    self.story.append(table)
                else:
                    self.story.append(Paragraph("No activity detected during this period.", self.styles['Normal']))
            except:
                self.story.append(Paragraph("No detailed distribution data available.", self.styles['Normal']))
        else:
            self.story.append(Paragraph("No detailed distribution data available.", self.styles['Normal']))
        
        self.story.append(Spacer(1, 0.4*inch))
    
    def _add_recommendations(self):
        """Add recommendations section"""
        heading = Paragraph("Insights & Recommendations", self.styles['Heading2'])
        self.story.append(heading)
        self.story.append(Spacer(1, 0.2*inch))
        
        recommendations = []
        
        # Generate recommendations based on data
        total_customers = self.analytics.total_customers or 0
        avg_dwell = self.analytics.avg_dwell_time or 0
        
        if total_customers > 50:
            recommendations.append("• High customer traffic detected. Consider increasing staff during peak hours.")
        elif total_customers < 10:
            recommendations.append("• Low customer traffic. Consider promotional activities to attract more customers.")
        
        if avg_dwell < 5:
            recommendations.append("• Short average dwell time suggests quick service or limited seating comfort.")
        elif avg_dwell > 30:
            recommendations.append("• Long dwell time indicates customers are comfortable. Ensure table turnover is optimized.")
        
        if self.analytics.peak_hours and self.analytics.peak_hours != "N/A":
            recommendations.append(f"• Peak hours identified at {self.analytics.peak_hours}. Optimize staffing for these periods.")
        
        # Zone-based recommendations
        if self.analytics.zone_occupation:
            try:
                zone_data = json.loads(self.analytics.zone_occupation)
                max_zone = max(zone_data, key=zone_data.get)
                min_zone = min(zone_data, key=zone_data.get)
                
                if zone_data[max_zone] > 0:
                    recommendations.append(f"• Zone {max_zone} has the highest occupation. Consider this area for premium seating or promotional displays.")
                if zone_data[min_zone] == 0:
                    recommendations.append(f"• Zone {min_zone} shows no activity. Consider repositioning tables or adding attractions to this area.")
            except:
                pass
        
        if not recommendations:
            recommendations.append("• Insufficient data for specific recommendations. Process more videos for better insights.")
        
        for rec in recommendations:
            self.story.append(Paragraph(rec, self.styles['Normal']))
            self.story.append(Spacer(1, 0.1*inch))
        
        self.story.append(Spacer(1, 0.3*inch))
        
        # Footer
        footer = Paragraph(
            "<i>This report was automatically generated by Café Analytics System</i>",
            self.styles['Normal']
        )
        self.story.append(footer)